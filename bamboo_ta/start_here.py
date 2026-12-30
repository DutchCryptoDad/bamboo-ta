"""
Interactive indicator browser for bamboo_ta.

Run from terminal:
    bta-start-here
    bta-start-here --list

The browser discovers all indicators from the package's public registry, so a
new properly exported indicator appears without changes to this script.

Controls:
    Up/Down or j/k : Move selection
    Enter          : Open category/indicator/doc
    Esc            : Back/exit
"""

from __future__ import annotations

import argparse
import curses
import io
import importlib
import sys
from contextlib import redirect_stderr, redirect_stdout
from functools import lru_cache
from pathlib import Path
from typing import Any


PACKAGE_DIR = Path(__file__).resolve().parent
# ``python bamboo_ta/start_here.py`` puts the package directory, rather than
# its parent, on sys.path. Add the repository/package parent so absolute
# ``bamboo_ta`` imports work for direct development execution as well as for
# installed console entry points.
if __package__ in (None, ""):
    package_parent = str(PACKAGE_DIR.parent)
    if package_parent not in sys.path:
        sys.path.insert(0, package_parent)


@lru_cache(maxsize=1)
def _indicator_catalog() -> dict[str, dict[str, Any]]:
    """Return all public indicators grouped by their owning category."""
    from bamboo_ta.testing import public_indicator_registry

    registry = public_indicator_registry()
    if registry.errors:
        details = "; ".join(f"{name}: {reason}" for name, reason in registry.errors.items())
        raise RuntimeError(f"Invalid bamboo_ta public indicator registry: {details}")

    catalog: dict[str, dict[str, Any]] = {}
    for name, function in registry.indicators.items():
        module_parts = function.__module__.split(".")
        if len(module_parts) < 2 or module_parts[0] != "bamboo_ta":
            continue
        category = module_parts[1]
        catalog.setdefault(category, {})[name] = function

    return {
        category: dict(sorted(indicators.items()))
        for category, indicators in sorted(catalog.items())
    }


def _discover_categories() -> list[str]:
    """Return categories that own at least one public indicator."""
    return [*list(_indicator_catalog()), "research"]


def _discover_indicators(category: str) -> list[str]:
    """Return every public indicator function owned by a category."""
    if category == "research":
        from bamboo_ta import research

        return sorted(research.__all__)
    return list(_indicator_catalog().get(category, {}))


def _resolve_indicator(category: str, indicator: str) -> Any | None:
    """Resolve a public indicator from the cached catalog."""
    if category == "research":
        from bamboo_ta import research

        return getattr(research, indicator) if indicator in research.__all__ else None
    return _indicator_catalog().get(category, {}).get(indicator)


def _load_indicator_doc(category: str, indicator: str) -> str:
    indicator_func = _resolve_indicator(category, indicator)
    if indicator_func is None:
        return f"Public indicator '{category}.{indicator}' was not found."

    # A module can expose several indicators or only a short source credit.
    doc = (indicator_func.__doc__ or "").strip()
    if doc:
        return doc

    module_name = indicator_func.__module__
    try:
        module = importlib.import_module(module_name)
    except Exception as exc:  # pragma: no cover - interactive surface
        return f"Could not import {module_name}.\n\nError:\n{exc}"

    doc = (module.__doc__ or "").strip()
    if doc:
        return doc

    return "Sorry, No information currently available for this indicator."


def _run_indicator_test(category: str, indicator: str, timeframe: str = "1d") -> str:
    try:
        import bamboo_ta as bta
    except Exception as exc:  # pragma: no cover - interactive surface
        return f"Could not import bamboo_ta.\n\nError:\n{exc}"

    indicator_func = _resolve_indicator(category, indicator)
    if indicator_func is None:
        return f"Public indicator '{category}.{indicator}' was not found."
    module_name = indicator_func.__module__

    buffer = io.StringIO()
    try:
        with redirect_stdout(buffer), redirect_stderr(buffer):
            if category == "research":
                from bamboo_ta.research._examples import example

                print(indicator_func(**example(indicator)))
            else:
                bta.test_indicator(indicator_func, timeframe=timeframe)
    except Exception as exc:  # pragma: no cover - interactive surface
        return f"Test execution failed for {module_name}.{indicator}.\n\nError:\n{exc}"

    output = buffer.getvalue().strip()
    return output if output else "No output"


def _draw_header(stdscr: curses.window, text: str) -> int:
    max_y, max_x = stdscr.getmaxyx()
    title = f" Bamboo-TA | {text} "
    stdscr.attron(curses.color_pair(2))
    stdscr.addnstr(0, 0, " " * max_x, max_x - 1)
    stdscr.addnstr(0, 2, title, max_x - 4)
    stdscr.attroff(curses.color_pair(2))
    return max_y


def _draw_footer(stdscr: curses.window, text: str) -> None:
    max_y, max_x = stdscr.getmaxyx()
    stdscr.attron(curses.color_pair(3))
    stdscr.addnstr(max_y - 1, 0, " " * max_x, max_x - 1)
    stdscr.addnstr(max_y - 1, 2, text, max_x - 4)
    stdscr.attroff(curses.color_pair(3))


def _menu(stdscr: curses.window, title: str, items: list[str]) -> int | None:
    cursor = 0
    top = 0

    while True:
        stdscr.erase()
        max_y, max_x = stdscr.getmaxyx()
        _draw_header(stdscr, title)
        _draw_footer(stdscr, "Up/Down or j/k: move | Enter: select | Esc: back")

        viewport_height = max(1, max_y - 2)
        if cursor < top:
            top = cursor
        if cursor >= top + viewport_height:
            top = cursor - viewport_height + 1

        visible = items[top : top + viewport_height]
        for idx, item in enumerate(visible, start=top):
            y = 1 + (idx - top)
            marker = "[x]" if idx == cursor else "[ ]"
            line = f" {marker} {item}"
            if idx == cursor:
                stdscr.attron(curses.color_pair(1))
                stdscr.addnstr(y, 1, line, max_x - 2)
                stdscr.attroff(curses.color_pair(1))
            else:
                stdscr.addnstr(y, 1, line, max_x - 2)

        stdscr.refresh()
        key = stdscr.getch()

        if key in (curses.KEY_UP, ord("k"), ord("K")):
            if items:
                cursor = (cursor - 1) % len(items)
        elif key in (curses.KEY_DOWN, ord("j"), ord("J")):
            if items:
                cursor = (cursor + 1) % len(items)
        elif key in (10, 13, curses.KEY_ENTER):
            if items:
                return cursor
        elif key == 27:  # ESC
            return None
        elif key == curses.KEY_RESIZE:
            continue


def _doc_viewer(
    stdscr: curses.window,
    title: str,
    content: str,
    allow_test: bool = False,
) -> str:
    lines = content.splitlines() or [""]
    top = 0

    while True:
        stdscr.erase()
        max_y, max_x = stdscr.getmaxyx()
        _draw_header(stdscr, title)
        if allow_test:
            _draw_footer(stdscr, "Up/Down or j/k: scroll | T: test indicator | Esc: back")
        else:
            _draw_footer(stdscr, "Up/Down or j/k: scroll | Esc: back")

        viewport_height = max(1, max_y - 2)
        if top < 0:
            top = 0
        if top > max(0, len(lines) - viewport_height):
            top = max(0, len(lines) - viewport_height)

        visible = lines[top : top + viewport_height]
        for i, line in enumerate(visible):
            stdscr.addnstr(1 + i, 1, line, max_x - 2)

        stdscr.refresh()
        key = stdscr.getch()

        if key in (curses.KEY_UP, ord("k"), ord("K")):
            top -= 1
        elif key in (curses.KEY_DOWN, ord("j"), ord("J")):
            top += 1
        elif key == curses.KEY_PPAGE:
            top -= viewport_height
        elif key == curses.KEY_NPAGE:
            top += viewport_height
        elif allow_test and key in (ord("t"), ord("T")):
            return "test"
        elif key == 27:  # ESC
            return "back"
        elif key == curses.KEY_RESIZE:
            continue


def _run(stdscr: curses.window) -> None:
    curses.curs_set(0)
    curses.use_default_colors()
    curses.start_color()
    curses.init_pair(1, curses.COLOR_BLACK, curses.COLOR_CYAN)
    curses.init_pair(2, curses.COLOR_BLACK, curses.COLOR_WHITE)
    curses.init_pair(3, curses.COLOR_BLACK, curses.COLOR_GREEN)
    stdscr.keypad(True)

    try:
        categories = _discover_categories()
    except Exception as exc:  # pragma: no cover - interactive surface
        _doc_viewer(stdscr, "Discovery error", str(exc))
        return
    if not categories:
        _doc_viewer(
            stdscr,
            "No categories",
            "No indicator categories were detected inside bamboo_ta.",
        )
        return

    while True:
        category_idx = _menu(stdscr, "Select category", categories)
        if category_idx is None:
            return

        category = categories[category_idx]
        indicators = _discover_indicators(category)
        if not indicators:
            _doc_viewer(
                stdscr,
                f"{category}: no indicators",
                "No indicator modules were found in this category.",
            )
            continue

        while True:
            indicator_idx = _menu(stdscr, f"Category: {category}", indicators)
            if indicator_idx is None:
                break

            indicator = indicators[indicator_idx]
            doc = _load_indicator_doc(category, indicator)
            action = _doc_viewer(stdscr, f"{category}.{indicator}", doc, allow_test=True)
            if action == "test":
                test_output = _run_indicator_test(category, indicator, timeframe="1d")
                _doc_viewer(stdscr, f"Test: {category}.{indicator}", test_output, allow_test=False)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Open the interactive Bamboo-TA indicator browser."
    )
    parser.add_argument(
        "--list",
        action="store_true",
        dest="list_indicators",
        help="list every auto-discovered public indicator and exit",
    )
    args = parser.parse_args(argv)
    if args.list_indicators:
        try:
            catalog = {
                category: _discover_indicators(category) for category in _discover_categories()
            }
        except Exception as exc:
            parser.error(str(exc))
        for category, indicators in catalog.items():
            print(f"{category} ({len(indicators)})")
            for indicator in indicators:
                print(f"  {indicator}")
        print(f"Total: {sum(len(indicators) for indicators in catalog.values())}")
        return 0
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        parser.error("the interactive browser requires a terminal")
    curses.wrapper(_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
