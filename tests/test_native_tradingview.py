"""Simulated exports exercise the importer and can never enter the real evidence store."""

import re
import sqlite3

import numpy as np
import pandas as pd
import pytest

from tools import native_tradingview as audit
from tools.local_pine import native as n
from tools.local_pine.slicing import candidate
from tools.local_pine.runtime import evaluate


def export(case):
    bars = n.pine.datasets()["btc"].iloc[:1001].copy()
    frame = bars.rename(columns={"volume": "BTA_volume"})
    frame["time"] = bars.index.as_unit("s").asi8
    frame["BTA_time"] = frame.time * 1000
    frame["BTA_closed"] = 1
    frame.iloc[-1, -1] = 0
    frame["BTA_index"] = np.arange(len(frame))
    frame["BTA_precision"] = n.CALIBRATION
    frame[re.findall(r'"(BTA_\w+)"', n.source(case))[-1]] = 1
    inputs = n.prepare(bars, case)
    if case in n.PATTERNS:
        frame["BTA_input"] = inputs.close
    results = evaluate(inputs, candidate(n.CASES[case]))
    for key in results:
        frame["BTA_" + key] = results[key].astype(float)
    return frame


@pytest.mark.parametrize("case", n.CASES)
def test_round_trip_and_timing(tmp_path, case, monkeypatch):
    monkeypatch.setattr(n, "ENGINE", tmp_path / "no-engine")
    path = tmp_path / "chart.csv"
    export(case).to_csv(path, index=False)
    bars, reference, precision = n.read_case(path, case, "1D")
    assert len(bars) == 1000 and precision == 12
    report = n.replay(case, bars, reference, precision)
    assert report["timing"]["status"] == "PASS"
    assert all(not row["compiler"]["differences"] for row in report["outputs"].values())
    assert len(report["outputs"]) == len(n.labels(case))


def test_identity_and_source_contract():
    assert set(audit.manifest()) == set(n.CASES)
    assert n.inventory()["ta.macd"] and n.inventory()["request.security"] == []
    for case in n.CASES:
        code = n.source(case)
        assert code.startswith("//@version=6") and code.count("plot(") <= 64
        assert "5.0[1]" not in code
        assert all(f'"BTA_{key}"' in code for key in n.labels(case))


@pytest.mark.parametrize("field", ["time", "BTA_time", "BTA_closed", "BTA_input", "BTA_index"])
def test_corrupt_rows_are_rejected(tmp_path, field):
    path = tmp_path / "bad.csv"
    frame = export("events")
    frame.iloc[20, frame.columns.get_loc(field)] = -1
    frame.to_csv(path, index=False)
    with pytest.raises(ValueError):
        n.read_case(path, "events", "1D")


def test_precision_and_wrong_study(tmp_path):
    path = tmp_path / "export.csv"
    frame = export("gaps")
    frame["BTA_precision"] = 1.23
    frame.to_csv(path, index=False)
    assert n.read_case(path, "gaps", "1D")[2] is None
    with pytest.raises(ValueError):
        n.read_case(path, "synthetic", "1D")
    with pytest.raises(ValueError):
        n.read_case(path, "gaps", "4h")


def test_events_and_gaps_are_exact():
    a = pd.DataFrame(dict(buy=[0.0, 1.0, 0.0], ema=[np.nan, 3.0, 4.0]))
    b = a.copy()
    b.loc[1, "buy"] -= 1e-12
    b.loc[0, "ema"] = 0
    result = n.metrics(a, b, 12)
    assert result["buy"]["first"] == 1
    assert result["ema"]["nan_differences"] == 1
    assert n.classify("FAIL", "MATCH") == "COMPILER_DIFF"
    assert n.classify("MATCH", "FAIL") == "PINETS_DIFF"
    assert n.classify("FAIL", "FAIL") == "BOTH_DIFFER"
    assert n.classify("PRECISION_UNKNOWN", "MATCH") == "OPEN"


def test_database_conflict_and_corruption(tmp_path):
    path = tmp_path / "events.csv"
    export("events").to_csv(path, index=False)
    hashes = audit.manifest()
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE exports (sha TEXT PRIMARY KEY,study,symbol,interval,source,data)")
        for _ in range(2):
            audit.store(db, path, "events", "TEST:TEST", "1D", hashes["events"])
        assert db.execute("SELECT COUNT(*) FROM exports").fetchone()[0] == 1
        with pytest.raises(ValueError, match="Conflicting"):
            audit.store(db, path, "events", "TEST:OTHER", "1D", hashes["events"])
        db.execute("UPDATE exports SET data=?", (b"tamper",))
        with pytest.raises(ValueError, match="digest"):
            audit.collect(db, hashes)


def test_unknown_precision_keeps_raw_difference_without_assigning_blame(tmp_path, monkeypatch):
    monkeypatch.setattr(n, "ENGINE", tmp_path / "no-engine")
    path = tmp_path / "test.csv"
    frame = export("gaps")
    frame["BTA_precision"] = 1.23
    frame["BTA_ema"] = frame.BTA_ema.round(2)
    frame.to_csv(path, index=False)
    report = n.replay("gaps", *n.read_case(path, "gaps", "1D"))
    assert report["status"] == "OPEN"
    assert report["outputs"]["ema"]["compiler"]["differences"] > 0
    assert report["outputs"]["ema"]["status"] == "OPEN"


def test_v6_candle_values_from_native_synthetic_exports():
    bars = n.pine.datasets()["wave"].iloc[:60]
    inputs = n.prepare(bars, "synthetic")
    out = evaluate(inputs, candidate(n.CASES["synthetic"]))
    assert out.ema.iloc[:4].isna().all() and out.ema.iloc[4] == 3
    assert out[["highest", "lowest", "stoch"]].iloc[:4].isna().all().all()
    assert out.stoch.iloc[9:11].eq(100).all()
    assert out.macd.first_valid_index() == bars.index[25]
    assert out.signal.first_valid_index() == out["hist"].first_valid_index() == bars.index[33]
    np.testing.assert_allclose(
        out.iloc[33][["macd", "signal", "hist"]],
        [-4.93759549098807, -1.4846004627751093, -3.4529950282129604],
        atol=1e-9,
        rtol=0,
    )
    gap = evaluate(n.prepare(bars, "gaps"), candidate(n.GAPS))
    assert gap.iloc[5][["wma", "rma", "rsi", "ema"]].isna().all()
    assert gap.wma.iloc[3] == 3 and gap.wma.iloc[6] == 5.5
    np.testing.assert_allclose(
        gap.rsi.iloc[7:13],
        [100, 25, 36.84210526315789, np.nan, np.nan, 48.93617021276596],
        atol=1e-9,
        rtol=0,
    )
    events = evaluate(n.prepare(bars, "events"), candidate(n.SIGNALS))
    assert events.buy.iloc[3] == 1 and events.cross.iloc[3] == 0
    assert events.cross.iloc[[5, 9, 10, 11]].eq(1).all()


def test_integer_ema_seed_and_legacy_behavior(tmp_path):
    bars = n.pine.datasets()["wave"].iloc[:8].copy()
    bars["close"] = [1.0, 1.0, 3.0, 1.0, 1.0, 3.0, 1.0, 3.0]
    code = n.PREFIX + 'plot(ta.ema(close > 2 ? 10 : 0, 3), "v")'
    for version in (5, 6):
        study = code.replace("version=6", f"version={version}")
        plan, run, _ = n.emitted(study, tmp_path / str(version))
        actual = run(bars)
        assert actual.equals(evaluate(bars, plan))
        assert actual.v.iloc[2] == pytest.approx(10 / 3 if version == 6 else 5)
        assert actual.v.iloc[:2].isna().all() == (version == 6)


def test_partial_market_never_enters_confirmed_results(tmp_path, monkeypatch):
    monkeypatch.setattr(n, "ENGINE", tmp_path / "no-engine")
    path = tmp_path / "market.csv"
    frame = export("market5")
    frame["time"] = frame.time.iloc[0] + np.arange(len(frame)) * 14400
    columns = ["time", "open", "high", "low", "close"] + [
        "BTA_" + k for k in n.labels("market5")[:31]
    ]
    frame[columns].to_csv(path, index=False)
    report = n.partial_market(path, "market5")
    assert report["status"] == "OPEN" and report["skipped"] == ["vwma"]
    assert len(report["outputs"]) == 30
    with pytest.raises(ValueError):
        n.read_case(path, "market5", "4h")


def test_recheck_requires_same_fixture_and_engine(tmp_path):
    import json

    history = dict(
        engine="0.13.2",
        findings=[
            dict(
                case="wave", output="ema", input_sha256="bars", source_sha256="study", status="OPEN"
            )
        ],
    )
    metric = dict(status="PRECISION_UNKNOWN", differences=0)
    case = dict(input_sha256="bars", source_sha256="study", pinets=dict(outputs={"ema": metric}))
    report = tmp_path / "report.json"
    report.write_text(json.dumps(dict(pinets="0.13.2", checks={"wave": case})))
    audit.recheck(history, report)
    assert history["findings"][0]["remaining_rows"] == 0
    assert history["findings"][0]["status"] == "OPEN"
    case["input_sha256"] = "different"
    report.write_text(json.dumps(dict(pinets="0.13.2", checks={"wave": case})))
    with pytest.raises(ValueError, match="Fixture"):
        audit.recheck(history, report)


@pytest.mark.parametrize("length", [5, 14])
def test_native_keltner_basis_precedes_bands_by_one_bar(tmp_path, length):
    """Both native v6 exports have a price seed before strict TR is ready."""
    code = (
        n.PREFIX
        + f"""
[b, u, d] = ta.kc(close, {length}, 1.5)
plot(b, "basis")
plot(u, "top")
plot(d, "bottom")
"""
    )
    # Price increases by two per bar. True range is three after the first
    # candle, so the first channel widths are exactly 1.5 * 3.
    close = np.arange(10.0, 10.0 + 2 * (length + 4), 2.0)
    frame = pd.DataFrame(dict(open=close, high=close + 1, low=close - 1, close=close, volume=1.0))
    plan, run, _ = n.emitted(code, tmp_path / "kc")
    actual = run(frame)
    pd.testing.assert_frame_equal(actual, evaluate(frame, plan), check_exact=True)
    seed = 10.0 + length - 1
    expected = pd.Series(seed + 2 * (frame.index - length + 1), index=frame.index)
    expected.iloc[: length - 1] = np.nan
    bands = expected.copy()
    bands.iloc[length - 1] = np.nan
    reference = pd.DataFrame(dict(basis=expected, top=bands + 4.5, bottom=bands - 4.5))
    pd.testing.assert_frame_equal(actual, reference, atol=1e-9, rtol=0)
    for count in (length - 1, length, length + 1):
        pd.testing.assert_frame_equal(
            run(frame.iloc[:count]), actual.iloc[:count], check_exact=True
        )


def test_companion_only_uses_complete_identical_windows():
    from tools.local_pine.native import companion_windows, pine

    bars = pine.datasets()["wave"].iloc[:30].copy()
    frame = bars.drop(columns="volume").copy()
    frame["BTA_vwma"] = (bars.close * bars.volume).rolling(5).sum() / bars.volume.rolling(5).sum()
    aligned = companion_windows(frame, bars, "market5")
    assert aligned["same_history"] and aligned["windows"] == 26
    assert aligned["status"] == "OPEN" and aligned["vwma"]["status"] == "PRECISION_UNKNOWN"
    frame.iloc[10, 0] += 0.1
    subset = companion_windows(frame, bars.iloc[1:], "market5")
    assert subset["windows"] == 20 and subset["identical"] == 28
    assert subset["vwma"]["differences"] == 0 and not subset["same_history"]
