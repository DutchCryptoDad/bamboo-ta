#!/usr/bin/env python3
"""Export docstring-driven indicator calculations to a timestamped HTML report."""

from __future__ import annotations

import functools
import html
import inspect
import re
import sys
import traceback
import warnings
from contextlib import redirect_stdout
from datetime import datetime
from io import StringIO
from pathlib import Path
from types import ModuleType
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if not __package__ and (ROOT / "bamboo_ta").is_dir():
    sys.path.insert(0, str(ROOT))

import bamboo_ta as bta
from bamboo_ta.strategy import clear_indicator_registry_cache
from bamboo_ta.testing import public_indicator_registry


PACKAGE_ROOT = ROOT / "bamboo_ta"
DATA_PATH = PACKAGE_ROOT / "data" / "BTC_USDT-1d.json"
METHOD_HEADING = re.compile(r"(?m)^# Method \d+(?::|\s+[—-]).*$")
METHOD_STOP = re.compile(
    r"(?m)^# (?:Method \d+(?::|\s+[—-])|Practical usage:).*$"
)
OHLCV_COLUMNS = ["open", "high", "low", "close", "volume"]


def docstring_section(docstring: str, heading: str) -> str:
    """Extract one top-level section from a repository-style docstring."""
    match = re.search(
        rf"(?ms)^{re.escape(heading)}(?:[ \t]*/[ \t]*Sources)?[ \t]*:"
        r"[ \t]*(?:\n)?(.*?)"
        r"(?=^[A-Z][A-Za-z +_/()-]*:\s*$|\Z)",
        docstring,
    )
    return inspect.cleandoc(match.group(1)) if match else ""


def load_ohlcv(path: Path = DATA_PATH) -> pd.DataFrame:
    """Load the bundled BTC/USDT fixture with a UTC DatetimeIndex."""
    frame = pd.read_json(path)
    if frame.shape[1] < 6:
        raise ValueError(f"Expected six OHLCV fields in {path}, found {frame.shape[1]}")
    frame = frame.iloc[:, :6].copy()
    frame.columns = ["date", *OHLCV_COLUMNS]
    frame["date"] = pd.to_datetime(frame["date"], unit="ms", utc=True)
    return frame.set_index("date", drop=True)


def discover_indicators() -> tuple[dict[tuple[str, str], Any], list[str]]:
    """Discover only authoritative public indicators and return registry errors."""
    registry = public_indicator_registry(bta)
    functions = {
        (function.__module__, name): function
        for name, function in registry.indicators.items()
    }
    errors = [f"{name}: {reason}" for name, reason in registry.errors.items()]
    return dict(sorted(functions.items())), errors


def numbered_methods(example: str) -> list[tuple[str, str, str]]:
    """Return independently executable (title, preamble, method block) tuples."""
    headings = list(METHOD_HEADING.finditer(example))
    if not headings:
        return [("Complete example", "", example)] if example.strip() else []
    preamble = example[: headings[0].start()].rstrip()
    methods = []
    for heading in headings:
        following = METHOD_STOP.search(example, heading.end())
        end = following.start() if following else len(example)
        methods.append(
            (
                heading.group(0).lstrip("# "),
                preamble,
                example[heading.start() : end].strip(),
            )
        )
    return methods


def execute_method(
    function: Any,
    preamble: str,
    method: str,
    source: pd.DataFrame,
) -> tuple[list[Any], str]:
    """Execute one docstring method and capture every invocation's return value."""
    results: list[Any] = []

    @functools.wraps(function)
    def capture(*args: Any, **kwargs: Any) -> Any:
        result = function(*args, **kwargs)
        results.append(result)
        return result

    # Python 3.14 wraps can lose resolved annotations on nested adapters.
    # The accessor needs them to bind the OHLCV columns during capture.
    capture.__annotations__ = dict(function.__annotations__)
    aliases: list[tuple[ModuleType, str, Any]] = []
    for candidate in list(sys.modules.values()):
        if not isinstance(candidate, ModuleType):
            continue
        candidate_name = getattr(candidate, "__name__", "")
        if candidate_name != "bamboo_ta" and not candidate_name.startswith("bamboo_ta."):
            continue
        for attribute, value in vars(candidate).items():
            if value is function or (
                inspect.isroutine(value)
                and inspect.unwrap(value) is inspect.unwrap(function)
            ):
                aliases.append((candidate, attribute, value))
                setattr(candidate, attribute, capture)

    # The accessor and IndicatorPipeline cache resolved callables. Clear that
    # cache only after the capture aliases are installed so their calls resolve
    # to the temporary wrapper instead of a stale original function.
    clear_indicator_registry_cache()

    namespace: dict[str, Any] = {"df": source.copy(deep=True)}
    stdout = StringIO()
    try:
        with redirect_stdout(stdout):
            if preamble:
                exec(preamble, namespace, namespace)
            # A docstring may demonstrate how to construct sample data. Reports always
            # calculate against the bundled fixture requested by this script.
            namespace["df"] = source.copy(deep=True)
            results.clear()
            exec(method, namespace, namespace)
    finally:
        for candidate, attribute, original in aliases:
            setattr(candidate, attribute, original)
        clear_indicator_registry_cache()

    return results, stdout.getvalue()


def indicator_signature(function: Any, export_name: str) -> str:
    """Render declared parameter names, types, defaults, and return type."""
    signature = inspect.signature(function)

    def normalize(value: str) -> str:
        return (
            value.replace("pandas.core.series.Series", "pd.Series")
            .replace("pandas.core.frame.DataFrame", "pd.DataFrame")
            .replace("pandas.Series", "pd.Series")
            .replace("pandas.DataFrame", "pd.DataFrame")
        )

    parameters = list(signature.parameters.values())
    lines = [f"def {export_name}("]
    inserted_keyword_marker = False
    has_var_positional = any(
        parameter.kind is inspect.Parameter.VAR_POSITIONAL
        for parameter in parameters
    )
    for position, parameter in enumerate(parameters):
        if (
            parameter.kind is inspect.Parameter.KEYWORD_ONLY
            and not has_var_positional
            and not inserted_keyword_marker
        ):
            lines.append("    *,")
            inserted_keyword_marker = True
        lines.append(f"    {normalize(str(parameter))},")
        next_kind = (
            parameters[position + 1].kind
            if position + 1 < len(parameters)
            else None
        )
        if (
            parameter.kind is inspect.Parameter.POSITIONAL_ONLY
            and next_kind is not inspect.Parameter.POSITIONAL_ONLY
        ):
            lines.append("    /,")

    closing = ")"
    if signature.return_annotation is not inspect.Signature.empty:
        closing += f" -> {normalize(inspect.formatannotation(signature.return_annotation))}"
    lines.append(f"{closing}:")
    return (
        "<h4>Indicator parameters</h4>"
        f"<pre><code>{html.escape(chr(10).join(lines))}</code></pre>"
    )


def positional_source(index: pd.Index, length: int, source: pd.DataFrame) -> pd.DataFrame:
    """Return source candles aligned by label or unambiguous full-length position."""
    if isinstance(index, pd.DatetimeIndex):
        return source.reindex(index)
    if length == len(source):
        aligned = source.copy()
        aligned.index = index
        return aligned
    return pd.DataFrame(index=index, columns=OHLCV_COLUMNS, dtype=float)


def result_frames(value: Any, source: pd.DataFrame, label: str = "result") -> list[tuple[str, pd.DataFrame]]:
    """Normalize supported return values into displayable DataFrames."""
    if isinstance(value, tuple):
        frames = []
        for number, item in enumerate(value, start=1):
            frames.extend(result_frames(item, source, f"{label} part {number}"))
        return frames
    if isinstance(value, pd.Series):
        name = str(value.name or label)
        calculated = value.to_frame(name=name)
    elif isinstance(value, pd.DataFrame):
        calculated = value.copy()
    elif isinstance(value, np.ndarray):
        array = np.asarray(value)
        if array.ndim == 1:
            calculated = pd.DataFrame({label: array})
        elif array.ndim == 2:
            calculated = pd.DataFrame(array, columns=[f"{label}_{i}" for i in range(array.shape[1])])
        else:
            calculated = pd.DataFrame({label: [repr(value)]})
    elif isinstance(value, (list, pd.Index)):
        calculated = pd.DataFrame({label: list(value)})
    else:
        calculated = pd.DataFrame({label: [value]}, index=[source.index[-1]])

    candles = positional_source(calculated.index, len(calculated), source)
    combined = candles.copy()
    for column in calculated.columns:
        combined[column] = calculated[column]
    combined.insert(0, "date", combined.index)
    return [(label, combined.tail(10).reset_index(drop=True))]


def dataframe_html(frame: pd.DataFrame) -> str:
    """Render a compact HTML table without truncating output columns."""
    with pd.option_context("display.max_columns", None, "display.max_colwidth", 120):
        return frame.to_html(index=False, border=0, classes="values", na_rep="—")


def build_report(source: pd.DataFrame) -> tuple[str, int, int, int]:
    """Execute all discovered methods and return HTML plus summary counts."""
    registry = public_indicator_registry(bta)
    functions, discovery_errors = discover_indicators()
    sections = []
    failures = len(discovery_errors)
    method_count = 0

    if discovery_errors:
        items = "".join(f"<li><code>{html.escape(error)}</code></li>" for error in discovery_errors)
        sections.append(
            '<section class="indicator failure-box"><h3>Module discovery failures</h3>'
            f"<ul>{items}</ul></section>"
        )

    for (module_name, name), function in functions.items():
        docstring = inspect.getdoc(function) or ""
        display_name = docstring_section(docstring, "Name") or name
        methods = numbered_methods(docstring_section(docstring, "Examples"))
        method_sections = []

        if not methods:
            failures += 1
            method_sections.append('<p class="failure">No executable Examples section found.</p>')

        for title, preamble, method in methods:
            method_count += 1
            method_id = f"{name}-{method_count}"
            try:
                results, stdout = execute_method(function, preamble, method, source)
                if not results:
                    raise RuntimeError("method did not invoke the documented function")
                tables = []
                for invocation, result in enumerate(results, start=1):
                    for part_label, frame in result_frames(
                        result, source, f"invocation {invocation}"
                    ):
                        tables.append(
                            f"<h5>{html.escape(part_label)}</h5>{dataframe_html(frame)}"
                        )
                stdout_html = (
                    f"<details><summary>Captured stdout</summary><pre>{html.escape(stdout)}</pre></details>"
                    if stdout.strip()
                    else ""
                )
                method_sections.append(
                    f'<details class="method" id="{method_id}" open>'
                    f'<summary><span class="success">PASS</span> {html.escape(title)}</summary>'
                    f'<pre>{html.escape(method)}</pre>{stdout_html}{"".join(tables)}</details>'
                )
            except Exception as exc:
                failures += 1
                method_sections.append(
                    '<details class="method failure-box" open>'
                    f'<summary><span class="failure">FAIL</span> {html.escape(title)}</summary>'
                    f'<pre>{html.escape(method)}</pre>'
                    f'<p>{html.escape(type(exc).__name__ + ": " + str(exc))}</p>'
                    f'<details><summary>Traceback</summary><pre>{html.escape(traceback.format_exc())}</pre></details>'
                    '</details>'
                )

        category = module_name.split(".")[1] if "." in module_name else "other"
        sections.append(
            f'<section class="indicator" id="{html.escape(name)}">'
            f'<h3>{html.escape(display_name)}</h3>'
            f'<p><code>{html.escape(module_name)}.{html.escape(name)}</code> · '
            f'category: {html.escape(category)} · methods: {len(methods)}</p>'
            f'{indicator_signature(function, name)}'
            f'{"".join(method_sections)}</section>'
        )

    generated = datetime.now().astimezone()
    source_tail = source.tail(10).reset_index()
    toc = "".join(
        f'<li><a href="#{html.escape(name)}">{html.escape(name)}</a></li>'
        for (_, name) in functions
    )
    report = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bamboo-TA indicator values {generated.isoformat()}</title>
<style>
body {{ font: 14px/1.45 system-ui, sans-serif; margin: 2rem; color: #18212b; background: #f6f8fa; }}
h1, h2, h3 {{ line-height: 1.2; }} code, pre {{ font-family: ui-monospace, SFMono-Regular, monospace; }}
pre {{ overflow-x: auto; padding: .8rem; background: #eef1f4; border-radius: 6px; }}
.summary, .indicator {{ background: white; margin: 1rem 0; padding: 1rem; border: 1px solid #d8dee4; border-radius: 8px; }}
.method {{ margin: .7rem 0; border-top: 1px solid #d8dee4; padding-top: .5rem; }}
summary {{ cursor: pointer; font-weight: 650; }} .success {{ color: #147d32; }} .failure {{ color: #b42318; }}
.failure-box {{ border-left: 4px solid #b42318; padding-left: .7rem; }}
.table-wrap, .values {{ overflow-x: auto; }} table.values {{ border-collapse: collapse; width: max-content; min-width: 100%; font-size: 12px; }}
.values th, .values td {{ border: 1px solid #d8dee4; padding: .28rem .45rem; text-align: right; white-space: nowrap; }}
.values th {{ position: sticky; top: 0; background: #eef1f4; }}
.toc {{ columns: 4 16rem; }} .toc li {{ break-inside: avoid; }}
</style></head><body>
<h1>Bamboo-TA Indicator Value Report</h1>
<div class="summary"><p>Generated: {html.escape(generated.isoformat())}<br>
Source: <code>{html.escape(str(DATA_PATH.relative_to(ROOT)))}</code><br>
Public exports accounted for: {len(registry.indicators) + len(registry.skipped) + len(registry.errors)} ·
indicators: {len(functions)} · skipped non-indicator exports: {len(registry.skipped)} ·
documented methods executed: {method_count} · failures: {failures}</p></div>
<h2>Source candles — last 10 rows</h2>{dataframe_html(source_tail)}
<h2>Indicators</h2><ol class="toc">{toc}</ol>
{"".join(sections)}
</body></html>"""
    return report, len(functions), method_count, failures


def main() -> int:
    """Write one timestamped report in the repository root."""
    warnings.simplefilter("ignore")
    source = load_ohlcv()
    report, indicator_count, method_count, failures = build_report(source)
    stamp = datetime.now().astimezone().strftime("%Y%m%d_%H%M%S_%z")
    output = ROOT / f"indicator_values_{stamp}.html"
    output.write_text(report, encoding="utf-8")
    print(f"Loaded {len(source)} candles from {DATA_PATH.relative_to(ROOT)}.")
    print(f"Discovered {indicator_count} indicator functions.")
    print(f"Executed {method_count} documented methods.")
    print(f"Method failures: {failures}")
    print(f"HTML report: {output}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
