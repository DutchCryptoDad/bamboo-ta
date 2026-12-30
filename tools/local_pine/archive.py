"""Read-only inventory. Never run archive text or resolve imports."""

import hashlib
import re
import sqlite3
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2] / "projects/local-pine-script-compiler"
RELIABILITY = PROJECT.parent / "pine-compiler-correctness-reliability"
LOCAL = RELIABILITY / "local"
POPULAR = [
    56992,
    7349,
    54012,
    21993,
    76072,
    27441,
    31225,
    1267,
    18846,
    53547,
    None,
    7063,
    7254,
    122593,
    97418,
    77971,
    7366,
    92709,
    64033,
    None,
    18305,
    3533,
    136059,
    14364,
    22617,
]
FEATURES = {
    "imports": r"\bimport\s",
    "mtf": r"\b(?:request\.|security\s*\()",
    "state": r"\b(?:varip|var|matrix|map|array|type|for|while)\b|:=",
    "functions": r"=>",
    "recurrence": r"\[\s*\d+\s*\]",
    "visual": r"\b(?:line|table|box|label|polyline)\.",
    "ml_hint": r"(?i)\b(?:knn|machine.learning|classifier|neural|lorentzian|kmeans)\b",
    "ta": r"\b(?:ta\.|(?:sma|ema|rsi|highest|lowest|stdev)\s*\()",
    "plots": r"\bplot(?:shape|char)?\s*\(",
}
PATTERNS = {key: re.compile(value) for key, value in FEATURES.items()}
STRIP = re.compile(r"""//[^\n]*|"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'""")
VERSION = re.compile(r"(?m)^[ \t]*//@version\s*=\s*(\d+)")


def rows(path, script_id=None):
    query = """SELECT s.id,v.version_id,v.source_code,v.license
        FROM scripts s JOIN script_versions v
        ON s.canonical_version=v.version_id AND v.script_id=s.id
        WHERE s.kind='indicator'"""
    if script_id is not None:
        query += " AND s.id=?"
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        yield from db.execute(query + " ORDER BY s.id", () if script_id is None else (script_id,))
    finally:
        db.close()


def describe(source):
    code = STRIP.sub(" ", source)
    flags = [name for name, rx in PATTERNS.items() if rx.search(code)]
    category = next(
        (
            letter
            for key, letter in [
                ("imports", "H"),
                ("ml_hint", "F"),
                ("mtf", "E"),
                ("state", "D"),
                ("recurrence", "C"),
                ("functions", "H"),
                ("ta", "B"),
            ]
            if key in flags
        ),
        "A",
    )
    if "plots" not in flags:
        category = "G" if "visual" in flags else "H"
    version = VERSION.search(source)
    return dict(
        sha256=hashlib.sha256(source.encode()).hexdigest(),
        version=version[1] if version else "unknown",
        category=category,
        flags=flags,
    )
