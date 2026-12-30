"""Noninteractive and terminal entry points share one catalog and execution engine."""

from __future__ import annotations
import argparse
import inspect
import sys
import pandas as pd

from bamboo_ta import __version__
from .catalog import entries, resolve, search, TAGS
from .data import load
from .engine import check_history, benchmark, code, compare, parameters, parse_pairs, run, table
from .presentation import Preferences, chart, copy, export, output, render


def parser():
    p = argparse.ArgumentParser(
        description="Open the interactive Bamboo-TA indicator browser or query it offline."
    )
    p.add_argument("--version", action="version", version=f"Bamboo TA {__version__}")
    actions = p.add_mutually_exclusive_group()
    actions.add_argument("--list", action="store_true", help="list all registered names")
    actions.add_argument("--search", metavar="WORDS")
    actions.add_argument(
        "--check", metavar="NAME", help="probe closed-candle history at three cut points"
    )
    actions.add_argument("--compare", nargs="+", metavar="NAME")
    for op in ("info", "params", "example", "run", "benchmark", "favorite", "unfavorite"):
        actions.add_argument("--" + op, metavar="NAME")
    for op in ("recent", "favorites", "history", "clear-history", "tags", "groups"):
        actions.add_argument("--" + op, action="store_true")
    p.add_argument("--category", type=str.lower)
    p.add_argument("--tag", action="append", choices=sorted(TAGS), default=[])
    p.add_argument("--group", help="favorite collection, default Favorites")
    p.add_argument(
        "--route", choices=["direct", "accessor", "pipeline", "freqtrade"], default="direct"
    )
    p.add_argument("--data", help="local OHLCV file")
    p.add_argument("--timeframe", help="aggregate to fixed interval, e.g. 4h or 1w")
    for key, hint in [
        ("set", "parameter=value"),
        ("map", "field=source_column"),
        ("bind", "input=column[,column]"),
        ("output", "1=column for comparison"),
    ]:
        p.add_argument("--" + key, metavar=hint, action="append", default=[])
    p.add_argument("--export", metavar="FILE", help="write new CSV, HTML or JSON")
    p.add_argument("--save", metavar="FILE.py", help="save generated source")
    p.add_argument("--copy", action="store_true", help="copy generated source")
    p.add_argument("--chart", action="store_true")
    p.add_argument("--rows", type=int, default=12)
    p.add_argument("--digits", type=int, default=4)
    p.add_argument("--repeat", type=int, default=5)
    p.add_argument("--theme", choices=["dark", "light"])
    p.add_argument("--key", metavar="action=character", action="append", default=[])
    return p


def selection(a, prefs):
    if a.category and a.category not in {e.category for e in entries().values()}:
        raise ValueError(f"Unknown category: {a.category}")
    items = search(a.search or "", a.category or "", tuple(a.tag))
    if a.recent or a.favorites or a.group:
        keys = (
            prefs.data["recent"]
            if a.recent
            else prefs.data["groups"].get(a.group or "Favorites", [])
        )
        allowed = {e.key: e for e in items}
        return [allowed[k] for k in keys if k in allowed]
    return items


def settings(values, count):
    common = []
    overrides = {}
    for pair in values:
        index, sep, rest = pair.partition(".")
        if sep and index.isdigit():
            if not 1 <= int(index) <= count:
                raise ValueError("Invalid comparison number")
            overrides.setdefault(int(index) - 1, []).append(rest)
        else:
            common.append(pair)
    return parse_pairs(common), {i: parse_pairs(v) for i, v in overrides.items()}


def dispatch(a):
    prefs = Preferences()
    if a.key or a.theme:
        from .presentation import KEYS

        keys = parse_pairs(a.key, typed=False)
        chosen = {**prefs.keys, **keys}
        if (
            set(chosen) != set(KEYS)
            or any(len(v) != 1 or not v.isprintable() for v in chosen.values())
            or len(set(chosen.values())) != len(chosen)
        ):
            raise ValueError("Use unique printable keys for " + ", ".join(KEYS))
        prefs.keys = chosen
        prefs.data["keys"].update(keys)
        if a.theme:
            prefs.data["theme"] = a.theme
        prefs.save()
    if a.clear_history:
        prefs.data.update(history=[], recent=[])
        prefs.save()
        return
    if a.favorite or a.unfavorite:
        e = resolve(a.favorite or a.unfavorite)
        active = prefs.favorite(e.key, a.group or "Favorites", remove=bool(a.unfavorite))
        print(e.key, "added" if active else "removed")
        return
    if a.history or a.groups or a.tags:
        print(
            "\n".join(
                prefs.data["history"] if a.history else prefs.data["groups"] if a.groups else TAGS
            )
        )
        return
    if not 0 <= a.digits <= 16 or a.rows < 1:
        raise ValueError("Use positive rows and 0–16 decimal places")
    if (a.copy or a.save) and not a.example:
        raise ValueError("--copy and --save require --example")
    mapping = parse_pairs(a.map, typed=False)
    bindings = parse_pairs(a.bind, typed=False)
    opts, overrides = settings(a.set, len(a.compare or []))
    name = a.info or a.example or a.params or a.run or a.benchmark or a.check
    if name:
        e = resolve(name)
        title = e.key
        if a.info or a.params:
            print(title, parameters(e), sep="\n")
            if a.info:
                print(
                    inspect.getdoc(e.func),
                    e.warning(opts),
                    "Validation: not verified for this configuration.",
                    sep="\n\n",
                )
            frame = pd.DataFrame([e.describe() | {"documentation": inspect.getdoc(e.func)}])
        elif a.example:
            text = code(
                e.key, a.route, opts, bindings, path=a.data, timeframe=a.timeframe, mapping=mapping
            )
            if a.save:
                output(a.save, text)
            if a.copy:
                copy(text)
            print(text)
            frame = pd.DataFrame([dict(name=title, source=text)])
        else:
            data = load(a.data, a.timeframe, columns=mapping)
            print(
                title,
                "·",
                a.data
                or (
                    "synthetic research example"
                    if e.research
                    else "bundled BTC/USDT example; auxiliary inputs may be synthetic"
                ),
            )
            print(e.warning(opts))
            if a.check:
                frame = check_history(e.key, data, opts, bindings, demo=not a.data)
                print(frame.to_string(index=False))
                print("Sampled prefix check only. No validation rating granted.")
            elif a.run:
                frame = table(run(e.key, data, opts, bindings, demo=not a.data))
                print(render(frame, a.rows, a.digits))
                if a.chart:
                    print(chart(frame))
            else:
                frame = pd.DataFrame(
                    [benchmark(e.key, data, opts, bindings, demo=not a.data, repeats=a.repeat)]
                )
                print(frame.to_string(index=False))
        prefs.remember("recent", title)
    elif a.compare:
        title = "Comparison"
        data = load(a.data, a.timeframe, columns=mapping)
        outputs = {int(i) - 1: key for i, key in parse_pairs(a.output, typed=False).items()}
        if any(i < 0 or i >= len(a.compare) for i in outputs):
            raise ValueError("Unknown comparison index")
        summary, pairs = compare(
            a.compare, data, opts, bindings, demo=not a.data, outputs=outputs, overrides=overrides
        )
        for i, key in enumerate(a.compare):
            print(key, resolve(key).warning({**opts, **overrides.get(i, {})}))
        print(summary.to_string(index=False), pairs.to_string(index=False), sep="\n\n")
        frame = pd.concat([summary, pairs], ignore_index=True)
    elif any(
        [a.list, a.search is not None, a.category, a.tag, a.recent, a.favorites, a.group, a.export]
    ):
        title = "Bamboo TA " + __version__
        items = selection(a, prefs)
        if a.search:
            prefs.remember("history", a.search)
        if a.list or not (a.search or a.recent or a.favorites or a.group):
            for cat in sorted({e.category for e in items}):
                group = [e.name for e in items if e.category == cat]
                print(f"{cat} ({len(group)})")
                for n in group:
                    print("  " + n)
        else:
            for item in items:
                print(f"{item.key}  {item.summary}")
        print(f"Total: {len(items)}")
        if a.export:
            frame = pd.DataFrame([item.describe() for item in items])
    else:
        if not sys.stdin.isatty() or not sys.stdout.isatty():
            if a.key or a.theme:
                return
            raise ValueError("the interactive browser requires a terminal. Try --list or --search")
        from .terminal import launch

        launch(prefs, a.data, a.timeframe, opts, bindings, mapping)
        return
    if a.export:
        export(a.export, frame, title)
    if a.check and not frame.prefix.eq("MATCH").all():
        return 2 if frame.prefix.eq("DIFFERENCE").any() else 1


def main(argv=None):
    p = parser()
    args = p.parse_args(argv)
    try:
        return dispatch(args) or 0
    except (Exception, KeyboardInterrupt) as exc:
        print(f"Browser: {exc or 'cancelled'}", file=sys.stderr)
        return 130 if isinstance(exc, KeyboardInterrupt) else 2
    return 0
