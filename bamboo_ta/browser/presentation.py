"""Local preferences, accessible plain text and offline exports."""

from __future__ import annotations

import html
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import numpy as np

from .engine import stats

KEYS = {
    "search": "/",
    "docs": "d",
    "run": "t",
    "code": "c",
    "favorite": "f",
    "group": "g",
    "recent": "r",
    "edit": "p",
    "chart": "v",
    "compare": "m",
    "theme": "l",
    "help": "?",
    "quit": "q",
    "export": "e",
    "history": "h",
    "files": "o",
    "copy": "y",
    "save": "s",
    "benchmark": "b",
    "check": "u",
    "filter": "a",
    "reset": "x",
    "next": "n",
    "select": " ",
    "favorites": "*",
    "bind": "i",
}


def state_path():
    base = os.environ.get("BAMBOO_TA_HOME")
    return (Path(base).expanduser() if base else Path.home() / ".bamboo-ta") / "browser.json"


class Preferences:
    """No candles, file paths, parameters or source code are persisted."""

    def __init__(self):
        self.path = state_path()
        self.data = {
            "groups": {"Favorites": []},
            "recent": [],
            "history": [],
            "theme": "dark",
            "keys": {},
        }
        if self.path.is_file():
            self.data.update(json.loads(self.path.read_text(encoding="utf-8")))
        self.keys = {**KEYS, **self.data["keys"]}
        if len(set(self.keys.values())) != len(self.keys) or not all(
            isinstance(k, str) and len(k) == 1 and k.isprintable() for k in self.keys.values()
        ):
            raise ValueError(f"Shortcuts must be unique printable characters in {self.path}")

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=self.path.parent, delete=False
        ) as out:
            json.dump(self.data, out, indent=2, ensure_ascii=False)
        os.replace(out.name, self.path)

    def remember(self, kind, value):
        if not value or os.environ.get("BAMBOO_TA_NO_HISTORY"):
            return
        self.data[kind] = [value] + [v for v in self.data[kind] if v != value][:29]
        self.save()

    def favorite(self, key, group="Favorites", *, remove=None):
        items = self.data["groups"].setdefault(group, [])
        if key in items and remove is not False:
            items.remove(key)
        elif key not in items and not remove:
            items.append(key)
        self.save()
        return key in items


def copy(text):
    commands = (
        [["pbcopy"]]
        if sys.platform == "darwin"
        else [["clip.exe"]]
        if os.name == "nt"
        else [["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]]
    )
    for argv in commands:
        if shutil.which(argv[0]):
            try:
                subprocess.run(
                    argv, input=text, text=True, check=True, timeout=4, capture_output=True
                )
                return
            except (OSError, subprocess.SubprocessError):
                continue
    raise ValueError("Clipboard unavailable. Save as a .py file instead.")


def output(path, text):
    with Path(path).expanduser().open("x", encoding="utf-8", newline="") as stream:
        stream.write(text)


def export(path, frame, title):
    """Never overwrite a file. Escape HTML values and spreadsheet formulas in text fields."""
    ext = Path(path).suffix.lower()
    if ext == ".json":
        text = frame.to_json(
            orient="split",
            date_format="iso",
            date_unit="ns",
            double_precision=15,
            default_handler=str,
        )
    elif ext == ".csv":

        def safe(v):
            return (
                "'" + v if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")) else v
            )

        df = frame.copy()
        df.columns = [safe(str(k)) for k in df.columns]
        df.index = df.index.map(safe)
        for k in df.select_dtypes(include=["object", "string"]):
            df[k] = df[k].map(safe)
        text = df.to_csv()
    elif ext == ".html":
        heading = html.escape(title)
        text = (
            '<!doctype html><meta charset="utf-8"><title>' + heading + "</title>"
            "<style>body{font:15px system-ui;margin:3%;color:#163d34}table{border-collapse:collapse}th,td{padding:7px;border:1px solid #ccc}th{background:#e2f5ee}tr:nth-child(even){background:#f5faf9}</style>"
            "<h1>" + heading + "</h1>" + frame.to_html(escape=True)
        )
    else:
        raise ValueError("Use .csv, .json or .html")
    output(path, text)


def chart(frame, width=68):
    """Pin each trace to its own scale and preserve gaps."""
    lines = []
    for col, x in frame.select_dtypes(include=["number", "bool"]).items():
        values = x.tail(max(width, 1)).to_numpy(dtype=float, na_value=np.nan)
        valid = values[np.isfinite(values)]
        if not len(valid):
            continue
        lo, hi = valid.min(), valid.max()
        chars = "▁▂▃▄▅▆▇█"
        trace = "".join(
            chars[round((v - lo) / (hi - lo or 1) * 7)] if np.isfinite(v) else " " for v in values
        )
        lines.append(f"{col}   {lo:.5g} .. {hi:.5g}\n{trace}")
    return "\n".join(lines) or "No numeric observations to plot."


def render(frame, rows=12, digits=4):
    def fmt(v):
        return f"{v:.{digits}f}"

    return (
        frame.tail(rows).to_string(float_format=fmt)
        + "\n\n"
        + stats(frame).to_string(index=False, float_format=fmt)
    )
