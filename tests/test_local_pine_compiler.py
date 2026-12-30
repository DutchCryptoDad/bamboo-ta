"""Private archive and optional engines are unnecessary for these tests."""

import importlib.util
import json
import sqlite3

import numpy as np
import pandas as pd
import pytest

from tools.local_pine import survey
from tools.local_pine.archive import describe
from tools.local_pine.generate import generate
from tools.local_pine.parser import Blocked, compile_source
from tools.local_pine.runtime import evaluate
from tools.local_pine.validation import validate

SOURCE = """//@version=6
indicator("Local")
n = input.int(3)
a = ta.sma(close, n)
b = ta.sma(close, n)
plot(a + b, title="Sum")
plot(close[1] > 2 ? 0 : na, title="Marker")
plot(ta.linreg(close, n, 0), title="Endpoint")
"""


def bars():
    x = np.arange(1.0, 9.0)
    return pd.DataFrame(
        dict(open=x, high=x + 1, low=x - 1, close=x, volume=x),
        index=pd.date_range("2020-01-01", periods=len(x), tz="UTC"),
    )


def test_graph_and_history():
    frame = bars()
    plan = compile_source(SOURCE)
    original = compile_source(SOURCE, False)
    assert len(plan["nodes"]) < len(original["nodes"])
    output = evaluate(frame, plan)
    assert output.equals(evaluate(frame, original))
    np.testing.assert_allclose(output.Sum, [np.nan, np.nan, 4, 6, 8, 10, 12, 14])
    assert output.Marker.notna().tolist() == [False] * 3 + [True] * 5
    np.testing.assert_allclose(
        output.Endpoint, [np.nan, np.nan, 3, 4, 5, 6, 7, 8], rtol=0, atol=1e-9
    )
    assert output.iloc[:5].equals(evaluate(frame.iloc[:5], plan))


@pytest.mark.parametrize(
    "expr",
    [
        "close[-1]",
        "close[n]",
        "request.security(close)",
        "close.__class__",
        "__import__('os')",
        "ta.unknown(close)",
        "close, offset=-1",
        "close); print(1",
        "ta.sma(close)",
    ],
)
def test_reject_unsafe_or_unknown(expr):
    with pytest.raises(Blocked):
        compile_source(SOURCE + f"plot({expr})")


def test_legacy_and_warmup():
    code = """//@version=4
study("Old")
plot(sma(close, 2), "Mean")
plot(tr, "Span")
plot(crossover(close, 3), "Up")
"""
    output = evaluate(bars(), compile_source(code))
    assert output.Up.tolist() == [False] * 3 + [True] + [False] * 4
    np.testing.assert_allclose(output.Span, [np.nan] + [2] * 7)
    assert output.Mean.iloc[-1] == 7.5
    for bad in ("x := 1", "strategy.entry(1)", "plot(close, offset=1)"):
        with pytest.raises(Blocked):
            compile_source(code + bad)


def test_generated_candidate(tmp_path):
    source = (
        SOURCE
        + """plot(close, "Sum")
plot(ta.ema(close, 2), "a'); raise AssertionError; #")
"""
    )
    plan = compile_source(source)
    generate(tmp_path, 42, plan, describe(source))
    spec = importlib.util.spec_from_file_location("pine_42", tmp_path / "pine_42.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    data = bars()
    data.index = [0, 0, 1, 1, 2, 2, 3, 3]
    inputs = [data[k] for k in data]
    actual = module.pine_42(*inputs)
    assert actual.equals(evaluate(data, plan))
    assert module.pine_42(*inputs, prefix="P", offset=1, fillna=0).equals(
        actual.shift().fillna(0).add_prefix("P_")
    )
    with pytest.raises(ValueError):
        module.pine_42(data.open.reset_index(drop=True), *inputs[1:])


def test_local_archive(tmp_path, monkeypatch):
    path = tmp_path / "test.db"
    with sqlite3.connect(path) as db:
        db.executescript("""
        CREATE TABLE scripts(id, canonical_version, kind);
        CREATE TABLE script_versions(script_id, version_id, source_code, license);
        INSERT INTO scripts VALUES(1,11,'indicator'),(2,12,'strategy'),(3,13,'indicator');
        """)
        db.executemany(
            "INSERT INTO script_versions VALUES(?,?,?,NULL)",
            [(1, 11, SOURCE), (1, 12, ""), (2, 12, SOURCE), (3, 13, "unsupported")],
        )
    monkeypatch.setattr(survey, "LOCAL", tmp_path)
    survey.survey(path, trial=True)
    report = json.loads((tmp_path / "trial.json").read_text())
    assert report["status"] == {"blocked": 1, "consistent": 1}
    assert len(report["popular"]) == 25
    metadata = dict(script_id=56992, version_id=116617, **describe(SOURCE))
    result = validate(tmp_path, metadata, SOURCE, compile_source(SOURCE))
    assert result["status"] == "OPEN"
    assert all(t["status"] == "PASS" for t in result["timing"].values())
