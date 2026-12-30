"""Regression cases for strategy-safe compiler defaults and reference disagreements."""

import numpy as np
import pandas as pd
import pytest

from tools import validate_pine as pine
from tools.local_pine.diagnostics import alternatives, diagnose
from tools.local_pine.runtime import evaluate
from tools.local_pine.slicing import candidate
from tools.local_pine.verification import exercise, route_checks
from tools.local_pine.verification_cases import GAPS, PREFIX, bamboo, missing_case


def test_default_preserves_signal_schema(tmp_path):
    result = route_checks(pine.datasets()["btc"].iloc[:160], tmp_path)
    assert result["default"]["status"] == result["signals"]["status"] == "PASS"
    assert result["default"]["missing"] == []
    assert result["default"]["module_sha256"] == result["signals"]["module_sha256"]


def test_nested_color_and_alert_keep_existing_plot_names():
    source = (
        PREFIX
        + """
plot(close)
plot(open, "Price")
plot(high, "Price")
up = close > open
down = close < open
tint = up ? color.green : (down ? color.red : color.gray)
bgcolor(tint)
alertcondition(down, "Sell")
"""
    )
    plan = candidate(source)
    assert plan["mode"] == "extracted"
    frame = pine.datasets()["btc"].iloc[:160]
    actual = evaluate(frame, plan)
    assert list(actual)[:3] == ["plot_4", "Price", "Price (line 6)"]
    assert actual["Sell"].equals(frame.close < frame.open)
    keys = [k for k, kind in plan["kinds"].items() if kind == "color"]
    assert len(keys) == 2
    assert actual[keys[0]].equals(frame.close > frame.open)
    assert actual[keys[1]].equals(frame.close < frame.open)


def test_unresolved_alert_cannot_be_a_complete_candidate():
    plan = candidate(PREFIX + 'plot(close)\nalert("dynamic")')
    assert plan["mode"] == "partial"
    assert "alert" in plan["omitted"][0][1]


def test_generated_skip_missing_contract(tmp_path):
    frame, expected = missing_case(pine.datasets()["wave"])
    case = exercise(GAPS, frame, expected, tmp_path / "gaps")
    assert case["formula"]["status"] == "PASS"
    assert case["timing"]["status"] == "PASS"
    assert case["graph_equal"]


@pytest.mark.parametrize(
    "version,op", [(5, "sma"), (5, "wma"), (5, "rsi"), (5, "stdev"), (6, "sma"), (6, "stdev")]
)
def test_gaps_preserve_valid_observation_count(version, op):
    frame = pine.datasets()["btc"].iloc[:150].copy()
    frame.iloc[[0, 1, 4, 5, 6, 12, 14, 15, 20, 118, 148, 149], 4] = 0
    keep = frame.volume != 0
    code = (
        PREFIX.replace("version=6", f"version={version}")
        + f'plot(ta.{op}(volume == 0 ? na : close, 5), "v")'
    )
    plan = candidate(code)
    observed = evaluate(frame, plan)
    compact = evaluate(frame[keep], plan).reindex(frame.index, method="ffill")
    pd.testing.assert_frame_equal(observed, compact, check_exact=True)
    assert evaluate(frame.assign(volume=0), plan).isna().all().all()
    assert observed.iloc[:15].equals(evaluate(frame.iloc[:15], plan))


@pytest.mark.parametrize("n", [5, 9, 14, 15, 24])
def test_hull_matches_bamboo_integer_windows(n):
    frame = pine.datasets()["btc"].iloc[:160]
    result = evaluate(frame, candidate(PREFIX + f'plot(ta.hma(close, {n}), "h")'))
    expected = bamboo(frame, n).hma
    np.testing.assert_allclose(result.h, expected, atol=1e-9, rtol=0, equal_nan=True)
    assert result.h.first_valid_index() == frame.index[n + int(np.sqrt(n)) - 2]


def test_diagnostic_requires_full_series_agreement():
    frame = pine.datasets()["btc"].iloc[:80]
    variant = alternatives(frame, 14)["ema"][1]
    assert variant.iloc[:13].isna().all()
    assert variant.iloc[13] == pytest.approx(frame.close.iloc[:14].mean())
    observed = pd.DataFrame({"ema": variant})
    metrics = {"ema": {"differences": 1}}
    assert diagnose(frame, observed, metrics, 14)["ema"]["reproduced"]
    observed.iloc[25, 0] += 1
    assert diagnose(frame, observed, metrics, 14)["ema"]["remaining"] == 1
    assert metrics["ema"]["differences"] == 1


def test_color_wrapper_and_nested_fill():
    plan = candidate(
        PREFIX
        + """
fill(plot(close, "Price"), plot(high, "Ceiling"), color=color.green)
plot(low, "Floor", color=color.new(close > open ? color.green : color.red, 50))
"""
    )
    bars = pine.datasets()["btc"].iloc[:50]
    result = evaluate(bars, plan)
    assert result.Price.equals(bars.close) and result.Ceiling.equals(bars.high)
    assert result.Floor.equals(bars.low)
    (name,) = [k for k, kind in plan["kinds"].items() if kind == "color"]
    assert result[name].equals(bars.close > bars.open)


def test_output_limit_is_visible():
    source = (
        PREFIX
        + 'plot(close, "Price")\n'
        + "".join(f"bgcolor(close > {n} ? color.red : na)\n" for n in range(129))
    )
    plan = candidate(source)
    assert "Price" in plan["outputs"] and len(plan["outputs"]) == 128
    assert plan["mode"] == "partial" and len(plan["omitted"]) == 2


def test_extra_outputs_cannot_claim_direct_plot_labels():
    plan = candidate(
        PREFIX
        + """
alertcondition(close > open, "Buy")
fill(plot(low, "Buy"), plot(high))
plotshape(close < open, "Buy")
plot(close, "")
"""
    )
    frame = pine.datasets()["wave"]
    result = evaluate(frame, plan)
    assert result["Buy"].equals(frame.close < frame.open)
    assert result[""].equals(frame.close)
    assert plan["kinds"]["Buy"] == "marker"


def test_direct_replay_checks_revision_and_values(tmp_path, monkeypatch):
    import json
    from tools.local_pine import survey
    from tools.local_pine.archive import describe

    source = PREFIX + 'plot(close, "Price")\nalertcondition(close > open, "Up")'
    previous = tmp_path / "previous.jsonl"
    record = dict(id=1, mode="direct", status="consistent", revision=2, **describe(source))
    previous.write_text(json.dumps(record))
    monkeypatch.setattr(survey, "rows", lambda path: [(1, 2, source, None)])
    result = survey.replay_direct(tmp_path, previous)
    assert result["identical"] == result["expanded"] == 1
    monkeypatch.setattr(survey, "candidate", lambda text: candidate(text.replace("close", "low")))
    assert survey.replay_direct(tmp_path, previous)["failed"] == [1]
    previous.write_text(json.dumps(dict(record, sha256="changed")))
    with pytest.raises(ValueError, match="revision"):
        survey.replay_direct(tmp_path, previous)
