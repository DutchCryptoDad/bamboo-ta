"""Responsive local terminal browser. The CLI remains usable without curses."""

from __future__ import annotations

import inspect
import shlex
import textwrap
import pandas as pd
from bamboo_ta import __version__, parameter_aliases
from .catalog import TAGS, entries, search
from .data import load
from .engine import (
    check_history,
    parameters,
    normalize,
    parse_pairs,
    code,
    run,
    table,
    compare,
    benchmark,
)
from .presentation import render, chart, copy, export, output


def launch(prefs, path, timeframe, opts, bindings, mapping):
    try:
        import curses
    except ImportError:
        # Python builds without the optional curses module still have all CLI commands.
        from .cli import main

        print("Line mode. Enter --search rsi, --info rsi, --run rsi, --help or q.")
        while True:
            line = input("bta> ").strip()
            if line in ("q", "quit"):
                return
            if line:
                try:
                    args = shlex.split(line)
                    if args and args[0].startswith("--"):
                        main(args)
                except (ValueError, SystemExit):
                    continue
    curses.wrapper(
        lambda screen: Browser(
            screen, curses, prefs, path, timeframe, opts, bindings, mapping
        ).loop()
    )


class Browser:
    def __init__(
        self,
        screen,
        terminal,
        prefs,
        path=None,
        timeframe=None,
        opts=None,
        bindings=None,
        mapping=None,
    ):
        self.s = screen
        self.c = terminal
        self.p = prefs
        self.k = prefs.keys
        self.path = path
        self.tf = timeframe
        self.mapping = mapping or {}
        self.defaults = opts or {}
        self.bindings = bindings or {}
        self.values = {}
        self.bound = {}
        self.query = self.tag = self.cat = self.group = ""
        self.categories = ["All", "Favorites", "Recent"] + sorted(
            {e.category for e in entries().values()}
        )
        self.ci = self.index = self.top = 0
        self.typing = self.side = False
        self.status = ""
        self.marked = []
        self.refresh()
        self.curs(False)
        self.s.keypad(True)
        try:
            self.c.mousemask(self.c.ALL_MOUSE_EVENTS)
        except (AttributeError, self.c.error):
            pass
        self.theme()

    def theme(self):
        c = self.c
        self.title = c.A_BOLD
        self.active = c.A_REVERSE
        self.body = 0
        if c.has_colors():
            try:
                c.start_color()
                light = self.p.data["theme"] == "light"
                fg, bg = (c.COLOR_BLACK, c.COLOR_WHITE) if light else (c.COLOR_WHITE, c.COLOR_BLACK)
                c.init_pair(1, fg, bg)
                c.init_pair(2, c.COLOR_BLACK, c.COLOR_CYAN)
                c.init_pair(3, c.COLOR_BLACK if light else c.COLOR_GREEN, bg)
                self.body = c.color_pair(1)
                self.active = c.color_pair(2) | c.A_BOLD
                self.title = c.color_pair(3) | c.A_BOLD
                self.s.bkgd(" ", self.body)
            except c.error:
                pass

    def curs(self, active):
        try:
            self.c.curs_set(int(active))
        except self.c.error:
            pass

    def refresh(self):
        selected = self.categories[self.ci]
        self.cat = selected if self.ci >= 3 else ""
        found = search(self.query, self.cat, (self.tag,) if self.tag else ())
        if self.ci in (1, 2):
            keys = (
                self.p.data["recent"]
                if self.ci == 2
                else self.p.data["groups"].get(self.group or "Favorites", [])
            )
            lookup = {e.key: e for e in found}
            found = [lookup[k] for k in keys if k in lookup]
        self.items = found
        self.index = self.top = 0

    def put(self, y, x, text, style=0, limit=None):
        h, w = self.s.getmaxyx()
        size = min(w - x - 1, limit or w)
        if 0 <= y < h and size > 0:
            safe = "".join(ch if ch.isprintable() else " " for ch in str(text))
            try:
                self.s.addnstr(y, x, safe, size, style or self.body)
            except self.c.error:
                pass

    def draw(self):
        h, w = self.s.getmaxyx()
        self.s.erase()
        if h < 9 or w < 36:
            self.put(0, 0, "Enlarge terminal or Esc")
            self.s.refresh()
            return
        self.put(
            0,
            0,
            f" BAMBOO TA   {__version__}    {len(entries()):,} functions    {self.tf or 'native'} · {self.path or 'demo data'}".ljust(
                w
            ),
            self.active,
        )
        self.put(
            1, 1, "Search " + self.query[-(w - 12) :] + ("▏" if self.typing else ""), self.title
        )
        self.left = 20 if w >= 82 else 0
        self.right = max(51, w // 2) if w >= 94 else w
        self.height = h - 6
        self.top = min(self.top, self.index)
        self.top = max(self.top, self.index - self.height + 1)
        if self.left:
            self.put(2, 1, "CATEGORIES", self.title)
            self.cat_top = max(0, self.ci - self.height + 1)
            for i, name in enumerate(
                self.categories[self.cat_top : self.cat_top + self.height], self.cat_top
            ):
                self.put(
                    3 + i - self.cat_top,
                    1,
                    name.ljust(17),
                    self.active if self.ci == i else self.body,
                    18,
                )
        pos = self.left + 1
        label = self.group if self.ci == 1 and self.group else self.categories[self.ci]
        self.put(
            2, pos, f"{label} · {len(self.items)}  {self.tag}", self.title, self.right - pos - 1
        )
        if not self.items:
            self.put(3, pos, "No matches. Esc clears.", self.title)
        for i, e in enumerate(self.items[self.top : self.top + self.height], self.top):
            star = "★" if e.key in self.p.data["groups"]["Favorites"] else " "
            marker = "+" if any(key == e.key for key, _, _ in self.marked) else " "
            label = f"{star}{marker} {e.name}".ljust(self.right - pos)
            self.put(
                3 + i - self.top,
                pos,
                label,
                self.active if i == self.index and not self.side else self.body,
                self.right - pos - 1,
            )
        if self.items and self.right < w:
            e = self.items[self.index]
            width = w - self.right - 3
            parts = [
                e.category.upper(),
                e.name,
                "",
                e.summary,
                ", ".join(e.tags),
                "",
                e.warning(self.values.get(e.key, self.defaults)),
                "",
                "PARAMETERS",
                *parameters(e).splitlines(),
            ]
            y = 2
            for j, part in enumerate(parts):
                if y >= h - 3:
                    break
                for line in textwrap.wrap(part, width) or [""]:
                    if y >= h - 3:
                        break
                    self.put(y, self.right + 1, line, self.title if j in (0, 1, 8) else self.body)
                    y += 1
        self.put(
            h - 3,
            1,
            self.status or (f"{len(self.marked)} marked · Tab categories · Enter docs · Esc back"),
            self.title,
        )
        keys = ["search", "run", "edit", "code", "favorite", "help"]
        self.put(h - 2, 1, "  ".join(f"{self.k[x]} {x}" for x in keys))
        self.put(
            h - 1,
            1,
            "Type to filter · Backspace deletes · Enter selects · Esc clears"
            if self.typing
            else f"{self.k['files']} data   {self.k['filter']} tags   {self.k['compare']} compare   {self.k['quit']} exit",
        )
        self.s.refresh()

    def prompt(self, title, initial=""):
        text = initial
        self.curs(True)
        try:
            while True:
                h, w = self.s.getmaxyx()
                self.put(h - 2, 0, title.ljust(w), self.active)
                self.put(h - 1, 0, ("> " + text[-max(1, w - 5) :]).ljust(w))
                self.s.move(h - 1, min(w - 2, len(text) + 2))
                self.s.refresh()
                key = self.s.get_wch()
                if key in ("\n", "\r", self.c.KEY_ENTER):
                    return text
                if key == "\x1b":
                    return None
                if key in ("\x7f", "\b", self.c.KEY_BACKSPACE):
                    text = text[:-1]
                elif key == "\x15":
                    text = ""
                elif isinstance(key, str) and key.isprintable():
                    text += key
        finally:
            self.curs(False)

    def choose(self, title, options):
        if not options:
            return None
        index = 0
        while True:
            self.s.erase()
            h, w = self.s.getmaxyx()
            self.put(0, 1, title, self.title)
            height = max(1, h - 3)
            start = max(0, index - height + 1)
            for i, x in enumerate(options[start : start + height], start):
                self.put(
                    i - start + 1, 1, str(x).ljust(w), self.active if i == index else self.body
                )
            self.put(h - 1, 1, "↑ ↓ Select · Enter confirm · Esc cancel")
            self.s.refresh()
            key = self.s.get_wch()
            if key == "\x1b":
                return None
            if key in ("\n", "\r", self.c.KEY_ENTER):
                return options[index]
            if key in (self.c.KEY_UP, "k"):
                index = (index - 1) % len(options)
            if key in (self.c.KEY_DOWN, "j"):
                index = (index + 1) % len(options)

    def view(self, title, text, frame=None, source=False):
        row = col = 0
        c = self.c
        while True:
            h, w = self.s.getmaxyx()
            lines = text.splitlines()
            if frame is None and not source:
                lines = [
                    s
                    for line in lines
                    for s in (textwrap.wrap(line, max(10, w - 4), replace_whitespace=False) or [""])
                ]
            row = max(0, min(row, len(lines) - max(1, h - 3)))
            self.s.erase()
            self.put(0, 0, f" {title}  {row + 1}/{len(lines)}".ljust(w), self.active)
            for i, line in enumerate(lines[row : row + max(1, h - 3)]):
                self.put(i + 1, 1, line[col:])
            self.put(
                h - 2, 1, self.status or "Arrows · PgUp/PgDn · Home/End · Esc back", self.title
            )
            action = (
                ["copy", "save"]
                if source
                else ["chart", "export"]
                if frame is not None
                else ["run", "edit", "code"]
            )
            self.put(h - 1, 1, "   ".join(f"{self.k[x]} {x}" for x in action))
            self.s.refresh()
            key = self.s.get_wch()
            self.status = ""
            if key in ("\x1b", self.k["quit"]):
                return
            if key in (c.KEY_UP, "k"):
                row -= 1
            elif key in (c.KEY_DOWN, "j"):
                row += 1
            elif key == c.KEY_LEFT:
                col = max(0, col - 10)
            elif key == c.KEY_RIGHT:
                col += 10
            elif key == c.KEY_PPAGE:
                row -= h - 3
            elif key == c.KEY_NPAGE:
                row += h - 3
            elif key == c.KEY_HOME:
                row = col = 0
            elif key == c.KEY_END:
                row = len(lines)
            elif key == self.k["export"] and frame is not None:
                name = self.prompt("New file (.csv, .json or .html)")
                if name:
                    export(name, frame, title)
                    self.status = "Exported"
            elif key == self.k["chart"] and frame is not None:
                self.view("Recent observations", chart(frame, max(10, w - 5)), source=True)
            elif key == self.k["copy"] and source:
                copy(text)
                self.status = "Copied"
            elif key == self.k["save"] and source:
                name = self.prompt("Save to new file")
                if name:
                    output(name, text)
                    self.status = "Saved"
            elif key in [self.k[x] for x in action] and not source and frame is None:
                return key

    def edit(self, e):
        opts = self.values.setdefault(e.key, normalize(e, self.defaults))
        while True:
            keys = [
                p
                for p in e.parameters.values()
                if p.kind not in (p.VAR_KEYWORD, p.VAR_POSITIONAL)
                and p.name not in parameter_aliases(e.func)
            ]
            choices = {
                f"{p.name}  =  {opts.get(p.name, p.default if p.default is not p.empty else '[input]')}": p
                for p in keys
            }
            pick = self.choose(f"{e.name} · Enter edit · Esc done", list(choices))
            if not pick:
                return
            p = choices[pick]
            if p.default is p.empty and any(
                t in str(p.annotation) for t in ("Series", "ndarray", "DataFrame")
            ):
                self.bind(e, p.name)
                continue
            if isinstance(p.default, bool) or str(p.annotation) in ("bool", "<class 'bool'>"):
                value = self.choose(p.name, ["true", "false", "default"])
            elif e.name == "supertrend" and p.name == "atr_mamode":
                value = self.choose(p.name, ["rma", "sma", "ema", "wma", "default"])
            else:
                value = self.prompt(f"{p} · empty resets", str(opts.get(p.name, "")))
            if value is None:
                continue
            candidate = dict(opts)
            if value in ("", "default"):
                candidate.pop(p.name, None)
            else:
                candidate.update(parse_pairs([f"{p.name}={value}"]))
            normalize(e, candidate)
            opts.clear()
            opts.update(candidate)

    def bind(self, e, key=None):
        key = key or self.choose("Bind to input column", list(e.parameters))
        if key:
            values = self.bound.setdefault(e.key, dict(self.bindings))
            fields = load(self.path, self.tf, columns=self.mapping).columns
            text = self.prompt(
                f"Columns: {', '.join(fields)} · comma for panel · empty resets",
                values.get(key, ""),
            )
            if text:
                values[key] = text
            elif text == "":
                values.pop(key, None)

    def data(self):
        path = self.prompt("Local CSV, JSON, Feather or Parquet · empty for demo", self.path or "")
        if path is None:
            return
        tf = self.prompt("Target timeframe (15m, 4h, 1d, 1w) · empty for original", self.tf or "")
        if tf is None:
            return
        frame = load(path or None, tf or None, columns=self.mapping)
        self.path, self.tf = path or None, tf or None
        self.marked.clear()
        self.status = f"Loaded {len(frame)} candles"

    def act(self, key, e):
        k = self.k
        opts = self.values.get(e.key, self.defaults)
        binds = self.bound.get(e.key, self.bindings)
        if key == k["edit"]:
            return self.edit(e)
        if key == k["bind"]:
            return self.bind(e)
        if key == k["reset"]:
            self.values[e.key] = {}
            self.bound[e.key] = {}
            self.status = "Defaults restored"
            return
        if key == k["favorite"]:
            self.status = (
                "Added to favorites" if self.p.favorite(e.key) else "Removed from favorites"
            )
            if self.ci == 1:
                self.refresh()
            return
        if key == k["group"]:
            group = self.prompt("Toggle in collection · enter a name")
            if group:
                self.status = "Added" if self.p.favorite(e.key, group) else "Removed"
            return
        if key == k["select"]:
            record = (e.key, dict(opts), dict(binds))
            if record in self.marked:
                self.marked.remove(record)
            else:
                self.marked.append(record)
            self.status = f"{len(self.marked)} marked · {k['compare']} compare"
            return
        if key in ("\n", "\r", self.c.KEY_ENTER, k["docs"]):
            self.p.remember("recent", e.key)
            desc = e.describe()
            text = (
                e.key
                + "\n"
                + desc["signature"]
                + "\n\n"
                + e.warning(opts)
                + "\nValidation: "
                + desc["validation"]
                + "\n\n"
                + parameters(e)
                + "\n\n"
                + (inspect.getdoc(e.func) or "")
            )
            follow = self.view(e.key, text)
            if follow:
                self.act(follow, e)
            return
        if key == k["code"]:
            route = self.choose("Generate Python", ["direct", "accessor", "pipeline", "freqtrade"])
            if route:
                src = code(
                    e.key,
                    route,
                    opts,
                    binds,
                    path=self.path,
                    timeframe=self.tf,
                    mapping=self.mapping,
                )
                self.view(e.key + " · " + route, src, source=True)
            return
        if key == k["export"]:
            path = self.prompt("Export filtered catalog to .csv, .json or .html")
            if path:
                export(path, pd.DataFrame([i.describe() for i in self.items]), "Bamboo TA")
            return
        if key not in (k["check"], k["run"], k["chart"], k["benchmark"], k["compare"]):
            return
        data = load(self.path, self.tf, columns=self.mapping)
        demo = not self.path
        if key == k["compare"]:
            if len(self.marked) < 2:
                raise ValueError("Mark at least two configurations with " + repr(k["select"]))
            if any(x[2] != self.marked[0][2] for x in self.marked):
                raise ValueError("Use identical column bindings")
            names = [x[0] for x in self.marked]
            overrides = {i: x[1] for i, x in enumerate(self.marked)}
            outputs = {}
            for i, name in enumerate(names):
                columns = list(
                    table(run(name, data, overrides[i], self.marked[i][2], demo=demo)).columns
                )
                if len(columns) > 1:
                    selected = self.choose("Compare output · " + name, columns)
                    if selected is None:
                        return
                    outputs[i] = selected
            summary, pairs = compare(
                names,
                data,
                bindings=self.marked[0][2],
                demo=demo,
                overrides=overrides,
                outputs=outputs,
            )
            self.view(
                "Comparison",
                summary.to_string(index=False) + "\n\n" + pairs.to_string(index=False),
                pd.concat([summary, pairs], ignore_index=True),
            )
            return
        self.p.remember("recent", e.key)
        note = (
            e.warning(opts)
            + "\n"
            + ("Demo · auxiliary inputs may be synthetic" if demo else self.path)
            + "\n"
        )
        if key == k["check"]:
            result = check_history(e.key, data, opts, binds, demo=demo)
            self.view(
                "Sampled history · no rating granted", note + result.to_string(index=False), result
            )
        elif key == k["benchmark"]:
            result = pd.DataFrame([benchmark(e.key, data, opts, binds, demo=demo)])
            self.view(e.key, note + result.to_string(index=False), result)
        else:
            frame = table(run(e.key, data, opts, binds, demo=demo))
            text = chart(frame) if key == k["chart"] else render(frame, 50)
            self.view(e.key, note + text, frame)

    def handle(self, key):
        c, k = self.c, self.k
        if self.typing:
            if key == "\x1b":
                self.query = ""
                self.typing = False
            elif key in ("\n", "\r", c.KEY_ENTER, c.KEY_DOWN, c.KEY_UP):
                self.typing = False
                self.p.remember("history", self.query)
                return True
            elif key in ("\b", "\x7f", c.KEY_BACKSPACE):
                self.query = self.query[:-1]
            elif key == "\x15":
                self.query = ""
            elif isinstance(key, str) and key.isprintable():
                self.query += key
            self.refresh()
            return True
        if key == k["quit"]:
            return False
        if key == "\x1b":
            if not (self.query or self.tag or self.ci or self.side):
                return False
            self.query = self.tag = ""
            self.ci = 0
            self.side = False
            self.refresh()
        elif key == k["search"]:
            self.typing = True
            self.side = False
            self.query = ""
            self.refresh()
        elif key == k["theme"]:
            self.p.data["theme"] = "light" if self.p.data["theme"] == "dark" else "dark"
            self.p.save()
            self.theme()
        elif key == k["help"]:
            self.view(
                "Shortcuts",
                "Tab switches panels. Arrows navigate. Esc clears filters or exits.\nCtrl-U clears input. Mark two studies or settings to compare.\n\n"
                + "\n".join(f"{v if v != ' ' else 'Space'}   {a}" for a, v in self.k.items()),
                source=True,
            )
        elif key == k["files"]:
            self.data()
        elif key == k["history"]:
            value = self.choose("Search history", self.p.data["history"])
            if value:
                self.query = value
                self.refresh()
        elif key == k["favorites"]:
            group = self.choose("Collections", list(self.p.data["groups"]))
            if group:
                self.group = group
                self.ci = 1
                self.refresh()
        elif key == k["recent"]:
            self.ci = 2
            self.refresh()
        elif key == k["filter"]:
            value = self.choose("Filter by tag", ["All", *sorted(TAGS)])
            if value:
                self.tag = "" if value == "All" else value
                self.refresh()
        elif key in ("\t", c.KEY_LEFT, c.KEY_RIGHT):
            self.side = not self.side
        elif key == k["next"]:
            self.ci = (self.ci + 1) % len(self.categories)
            self.refresh()
        elif key == c.KEY_MOUSE:
            _, x, y, _, state = c.getmouse()
            if state & getattr(c, "BUTTON4_PRESSED", 0):
                self.index = max(0, self.index - 3)
            elif state & getattr(c, "BUTTON5_PRESSED", 0):
                self.index = max(0, min(len(self.items) - 1, self.index + 3))
            elif 3 <= y < 3 + self.height:
                if x < self.left and y - 3 + self.cat_top < len(self.categories):
                    self.ci = y - 3 + self.cat_top
                    self.side = False
                    self.refresh()
                elif self.left <= x < self.right and y - 3 + self.top < len(self.items):
                    self.index = y - 3 + self.top
                    self.side = False
                    if state & c.BUTTON1_DOUBLE_CLICKED:
                        self.act(k["docs"], self.items[self.index])
        elif key in (
            c.KEY_UP,
            c.KEY_DOWN,
            "j",
            "k",
            c.KEY_NPAGE,
            c.KEY_PPAGE,
            c.KEY_HOME,
            c.KEY_END,
        ):
            step = -1 if key in (c.KEY_UP, "k") else 1
            if self.side:
                self.ci = (self.ci + step) % len(self.categories)
                self.group = ""
                self.refresh()
            elif self.items:
                if key == c.KEY_HOME:
                    self.index = 0
                elif key == c.KEY_END:
                    self.index = len(self.items) - 1
                elif key == c.KEY_NPAGE:
                    self.index = min(len(self.items) - 1, self.index + self.height)
                elif key == c.KEY_PPAGE:
                    self.index = max(0, self.index - self.height)
                else:
                    self.index = (self.index + step) % len(self.items)
        elif self.side and key in ("\n", "\r", c.KEY_ENTER):
            self.side = False
        elif self.items:
            self.act(key, self.items[self.index])
        return True

    def loop(self):
        while True:
            self.draw()
            key = self.s.get_wch()
            self.status = ""
            try:
                if min(self.s.getmaxyx()) < 9 or self.s.getmaxyx()[1] < 36:
                    if key in ("\x1b", self.k["quit"]):
                        break
                elif not self.handle(key):
                    break
            except Exception as exc:
                self.status = str(exc) or type(exc).__name__
