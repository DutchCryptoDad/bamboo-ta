"""Run registered callables and generate reproducible examples without evaluating user code."""

from __future__ import annotations

import inspect
import json
import time
import tracemalloc
from statistics import median
import numpy as np
import pandas as pd

import bamboo_ta as bta
from bamboo_ta._example_inputs import build_call_plan
from bamboo_ta._options import normalize_alias
from .catalog import resolve
from .data import load


def parse_pairs(items, *, typed=True):
    result = {}
    for item in items or []:
        key, sep, text = item.partition("=")
        key = key.strip()
        if not sep or not key or not text:
            raise ValueError("Expected name=value")
        if key in result:
            raise ValueError(f"Duplicate option: {key}")
        value = text
        if typed:
            literal = {"none": "null", "true": "true", "false": "false"}.get(text.lower(), text)
            try:
                value = json.loads(literal)
            except json.JSONDecodeError:
                pass
            if isinstance(value, float) and not np.isfinite(value):
                raise ValueError("Use finite numbers")
        result[key] = value
    return result


def parameters(entry):
    aliases = bta.parameter_aliases(entry.func)
    lines = []
    for name, p in entry.parameters.items():
        if name in aliases:
            continue
        options = [key for key, v in aliases.items() if v == name]
        lines.append(str(p) + ("  (alias: " + ", ".join(options) + ")" if options else ""))
    return "\n".join(lines)


def normalize(entry, settings):
    kwargs = dict(settings or {})
    if not entry.research:
        normalize_alias(entry.name, kwargs)
        for alias, canonical in bta.parameter_aliases(entry.func).items():
            if alias in kwargs:
                value = kwargs.pop(alias)
                if value is not None:
                    if canonical in kwargs and kwargs[canonical] != value:
                        raise ValueError(f"Conflicting values for {canonical} and {alias}")
                    kwargs[canonical] = value
    for key, value in kwargs.items():
        p = entry.parameters.get(key)
        if p is None or p.kind in (p.VAR_KEYWORD, p.VAR_POSITIONAL):
            raise ValueError(f"Unknown parameter {key} for {entry.name}")
        if value is not None and type(p.default) is bool and type(value) is not bool:
            raise ValueError(f"{key} expects true or false")
        if type(p.default) is int and value is not None and type(value) is not int:
            raise ValueError(f"{key} expects an integer")
    return kwargs


def columns(frame, bindings):
    args = {}
    for param, names in (bindings or {}).items():
        keys = [key.strip().lower() for key in names.split(",")]
        if not set(keys) <= set(frame.columns):
            raise ValueError(f"Missing column for {param}: {names}")
        args[param] = (
            frame[keys[0]]
            if len(keys) == 1 and param not in ("universe", "universe_volume")
            else frame[keys]
        )
    return args


def prepare(name, frame, settings=None, bindings=None, *, demo=True):
    """Return direct-call kwargs. Real market inputs always take precedence over demo fixtures."""
    entry = resolve(name)
    opts = normalize(entry, settings)
    bound = columns(frame, bindings)
    if set(opts) & set(bound):
        raise ValueError("Do not set and bind the same parameter")
    for key in bound:
        if key not in entry.parameters:
            raise ValueError(f"Unknown input: {key}")
    if entry.research:
        if demo and not bound:
            args = bta.research.example(entry.name)
        else:
            args = {}
            for key, p in entry.parameters.items():
                if key in opts or key in bound or p.default is not p.empty:
                    continue
                if key == "data":
                    args[key] = frame.copy()
                elif key == "index":
                    args[key] = frame.index
                elif key in frame:
                    args[key] = frame[key]
                elif key == "returns":
                    args[key] = frame.close.pct_change(fill_method=None).iloc[1:]
                else:
                    raise ValueError(f"Supply {key} explicitly with --set or --bind")
    else:
        plan = build_call_plan(entry.func, frame)
        if plan.args:
            raise ValueError("This callable requires positional inputs")
        args = plan.kwargs
        if not demo:
            for key in plan.additional_markets:
                if key not in bound:
                    if key == "benchmark" and key in frame:
                        args[key] = frame[key]
                    else:
                        raise ValueError(f"Supply --bind {key}=COLUMN (comma-separated for panels)")
            for key, source in plan.input_bindings.items():
                if key in opts or key in bound:
                    continue
                if source in ("dated_ohlcv", "synthetic_ohlcv"):
                    args[key] = frame.copy()
                    args[key]["date"] = frame.index
                elif source not in (
                    "close",
                    "open",
                    "high",
                    "low",
                    "volume",
                    "timestamp_series",
                    "benchmark",
                    "close_array",
                    "close_diff_array",
                ):
                    if key in frame:
                        args[key] = frame[key]
                    elif source.startswith("deterministic_"):
                        raise ValueError(f"Specify --set {key}=VALUE for your data")
                    else:
                        raise ValueError(f"Specify --bind {key}=COLUMN for your data")
    args.update(opts)
    args.update(bound)
    inspect.signature(entry.func).bind(**args)
    return args


def run(name, frame=None, settings=None, bindings=None, *, demo=None):
    """Execute one study, using bundled inputs only when a frame is omitted or demo=True."""
    if demo is None:
        demo = frame is None
    frame = load() if frame is None else frame.copy(deep=True)
    return resolve(name).func(**prepare(name, frame, settings, bindings, demo=demo))


def benchmark(name, frame, settings=None, bindings=None, *, demo=False, repeats=5):
    """Median callable time after warmup. Memory is measured separately with tracemalloc."""
    if not 1 <= repeats <= 100:
        raise ValueError("Use 1–100 repeats")
    fn = resolve(name).func

    def inputs():
        return prepare(name, frame.copy(deep=True), settings, bindings, demo=demo)

    fn(**inputs())
    times = []
    for _ in range(repeats):
        kw = inputs()
        start = time.perf_counter_ns()
        fn(**kw)
        times.append((time.perf_counter_ns() - start) / 1e6)
    kw = inputs()
    if tracemalloc.is_tracing():
        raise RuntimeError("Memory tracing already in use")
    tracemalloc.start()
    try:
        fn(**kw)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    return dict(median_ms=median(times), peak_python_bytes=peak, repeats=repeats)


def table(value):
    """Keep pandas indexes intact. Flatten heterogeneous values only for display."""
    if isinstance(value, pd.Series):
        return value.to_frame()
    if isinstance(value, pd.DataFrame):
        return value
    if isinstance(value, tuple) and all(isinstance(x, (pd.DataFrame, pd.Series)) for x in value):
        return pd.concat([table(x).add_prefix(f"{i}.") for i, x in enumerate(value)], axis=1)
    if isinstance(value, dict):
        return pd.DataFrame({"key": list(value), "value": list(value.values())})
    if isinstance(value, (list, tuple, np.ndarray, pd.Index)):
        try:
            return pd.DataFrame(value)
        except (TypeError, ValueError):
            pass
    return pd.DataFrame({"value": [value]})


def stats(frame):
    rows = []
    for col, x in frame.items():
        row = dict(
            column=str(col),
            first_valid=x.first_valid_index(),
            valid=x.count(),
            missing=x.isna().sum(),
        )
        if pd.api.types.is_numeric_dtype(x):
            row.update(minimum=x.min(), mean=x.mean(), maximum=x.max())
        rows.append(row)
    return pd.DataFrame(rows)


def compare(
    names, frame, settings=None, bindings=None, *, demo=False, outputs=None, overrides=None
):
    """Compare a named output per study on shared labels. Only binary/ternary events get agreement."""
    if len(names) < 2:
        raise ValueError("Compare at least two functions")
    series = {}
    summary = []
    for i, name in enumerate(names):
        e = resolve(name)
        if e.research:
            raise ValueError("Comparison requires candle series on the same market")
        opts = {**(settings or {}), **(overrides or {}).get(i, {})}
        out = table(run(name, frame, opts, bindings, demo=demo))
        selected = (outputs or {}).get(i)
        if selected is None:
            selected = next((k for k, x in out.items() if pd.api.types.is_numeric_dtype(x)), None)
        if selected not in out:
            raise ValueError(f"Select a numeric output from {list(out)}")
        s = out[selected]
        if (
            not isinstance(s, pd.Series)
            or not s.index.equals(frame.index)
            or not pd.api.types.is_numeric_dtype(s)
        ):
            raise ValueError(
                f"{name}: comparison requires one numeric column aligned to input candles"
            )
        label = f"{i + 1}.{e.name}.{selected}"
        series[label] = s
        summary.append(
            dict(
                study=label,
                category=e.category,
                settings=json.dumps(opts),
                first_valid=s.first_valid_index(),
                missing=s.isna().sum(),
                **benchmark(name, frame, opts, bindings, demo=demo, repeats=3),
            )
        )
    pairs = []
    for i, (lkey, left) in enumerate(series.items()):
        for rkey, right in list(series.items())[i + 1 :]:
            both = (
                pd.concat([left, right], axis=1)
                .replace([np.inf, -np.inf], np.nan)
                .dropna()
                .astype(float)
            )
            x, y = both.iloc[:, 0], both.iloc[:, 1]
            corr = x.corr(y) if x.nunique() > 1 and y.nunique() > 1 else np.nan
            binary = len(x) > 0 and both.isin([-1, 0, 1]).all().all()
            pairs.append(
                dict(
                    left=lkey,
                    right=rkey,
                    overlap=len(x),
                    correlation=corr,
                    agreement_pct=100 * x.eq(y).mean() if binary else np.nan,
                )
            )
    return pd.DataFrame(summary), pd.DataFrame(pairs)


def code(
    name, route="direct", settings=None, bindings=None, *, path=None, timeframe=None, mapping=None
):
    """Produce executable source using only validated identifiers and literal options."""
    e = resolve(name)
    opts = normalize(e, settings)
    # Legacy accessor methods use different default windows. Match the direct API.
    if route == "accessor" and e.name in ("simple_moving_average", "exponential_moving_average"):
        opts.setdefault("length", e.parameters["length"].default)
    demo = path is None
    frame = load(path, timeframe, columns=mapping)
    kw = prepare(e.key, frame, opts, bindings, demo=demo)
    plan = None if e.research else build_call_plan(e.func, frame)
    if route not in ("direct", "accessor", "pipeline", "freqtrade"):
        raise ValueError("Unknown route")
    if route == "freqtrade":
        if e.research or not plan.interface_bindable or plan.additional_markets or bindings:
            raise ValueError(
                "Freqtrade requires ordinary candle inputs. No synthetic data or research outcomes."
            )
        if opts.get("lookahead") is True or opts.get("offset", 0) < 0:
            raise ValueError("Unsafe options for Freqtrade")
        if "lookahead" not in e.parameters:
            raise ValueError("No explicit causal mode available")
        opts["lookahead"] = False
        value = e.func(**{**kw, **opts})
        if not isinstance(value, (pd.Series, pd.DataFrame)) or not value.index.equals(frame.index):
            raise ValueError("Expected aligned candle outputs")
        arguments = [
            f"{k}=dataframe[{v!r}]" for k, v in plan.input_bindings.items() if k not in opts
        ]
        arguments.extend(f"{k}={v!r}" for k, v in opts.items())
        return (
            "import bamboo_ta as bta\nimport pandas as pd\n\n# Insert this method into your strategy. Review input availability before use.\n"
            "def populate_indicators(self, dataframe, metadata):\n"
            f"    values = bta.{e.name}({', '.join(arguments)})\n"
            "    if isinstance(values, pd.Series):\n        values = values.to_frame()\n"
            "    return dataframe.join(values, how='left')\n"
        )
    lines = [
        "import bamboo_ta as bta",
        "from bamboo_ta.browser import load, prepare",
        f"df = load({str(path) if path else None!r}, {timeframe!r}, columns={mapping!r})",
    ]
    if e.research or not plan.interface_bindable:
        if not e.research and route != "direct":
            raise ValueError("Use direct mode for this nonstandard input contract")
        lines.append(f"args = prepare({e.key!r}, df, {opts!r}, {bindings!r}, demo={demo!r})")
        if route == "direct":
            lines.append(f"result = bta.{'research.' if e.research else ''}{e.name}(**args)")
        elif route == "accessor":
            lines.append(f"result = df.bta.research({e.name!r}, **args)")
        else:
            lines.append(
                f"result = bta.research.run_many({{'study': ({e.name!r}, args)}})['study']"
            )
    else:
        if plan.additional_markets or bindings:
            lines.append(f"args = prepare({e.key!r}, df, {opts!r}, {bindings!r}, demo={demo!r})")
            if route != "direct":
                lines.append(
                    f"args = {{k: args[k] for k in {sorted(set(opts) | set(plan.additional_markets) | set(bindings or {}))!r}}}"
                )
            args = "**args"
        else:
            params = [f"{k}={v!r}" for k, v in opts.items()]
            if route == "direct":
                params = [
                    f"{k}=df[{v!r}]" for k, v in plan.input_bindings.items() if k not in opts
                ] + params
            args = ", ".join(params)
        if route == "direct":
            lines.append(f"result = bta.{e.name}({args})")
        elif route == "accessor":
            lines.append(f"result = df.bta.{e.name}({args})")
        else:
            lines.extend(
                [
                    "pipeline = bta.IndicatorPipeline()",
                    f"pipeline.add({e.name!r}, alias='study'{', ' if args else ''}{args})",
                    "pipeline.run(df.copy(), show_progress=False)",
                    "result = pipeline.get_result('study')",
                ]
            )
    return "\n".join(lines) + "\n"


def check_history(name, frame, settings=None, bindings=None, *, demo=False):
    """Probe the exact user settings. This does not grant any validation level."""
    entry = resolve(name)
    if entry.research or len(frame) < 8:
        raise ValueError("This check requires a candle function and at least eight bars")

    def calc(data):
        result = table(run(entry.key, data, settings, bindings, demo=demo))
        if not result.index.equals(data.index):
            raise ValueError("Unavailable for projections, summaries or nonaligned results")
        return result

    full = calc(frame)
    rows = []
    for end in sorted({len(frame) // 2, 3 * len(frame) // 4, len(frame) - 1}):
        try:
            prefix = calc(frame.iloc[:end])
            expected = full.iloc[:end]
            if not expected.notna().any().any():
                status = "OPEN: no usable observations"
            else:
                # The exact comparison also catches changed event timestamps and missingness.
                status = "MATCH" if prefix.equals(expected) else "DIFFERENCE"
        except (ValueError, TypeError, IndexError) as exc:
            status = f"OPEN: {exc}"
        rows.append(dict(candles=end, last=frame.index[end - 1], prefix=status))
    return pd.DataFrame(rows)
