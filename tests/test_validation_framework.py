"""Positive and adversarial acceptance tests for the offline validation gate."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from tools import validate_tradingview as tv
from tools.validation_pilot import CASES, fixture, oracle, pilot


def test_independent_pilot_and_catalog(tmp_path):
    assert not pilot(tmp_path)
    for path in (tmp_path / "analytical").glob("*/manifest.json"):
        report = json.loads(path.read_text())
        assert report["profile"] == "mathematical"
        assert report["validation"]["level"] == "V2"
        assert not report["unmapped"]
    for name, count in (("supertrend", 6), ("double_macd_x", 18), ("nadaraya_watson_smoothers", 5)):
        active = json.loads((tmp_path/"analytical"/name/"manifest.json").read_text())
        default = json.loads((tmp_path/"defaults"/name/"manifest.json").read_text())
        assert len(active["outputs"]) == len(default["outputs"]) == count
        assert default["settings"]["params"] == {}
        assert all(m["status"] == "MATCH" and not m["nan_differences"]
                   for m in active["outputs"].values())
        if name != "double_macd_x":
            assert default["validation"]["level"] == "V2"
            continue
        assert default["validation"]["level"] == "V1"
        disabled = {key for key, m in default["outputs"].items() if m["status"] == "NO_TRANSITION"}
        assert disabled == {"hidden_bearish_div", "hidden_bullish_div",
                            "short_counter_signal", "long_counter_signal"}
        for key in disabled:
            assert default["outputs"][key]["actual_nonzero"] == 0
            signal = active["outputs"][key]
            assert signal["exact"] and 0 < signal["actual_nonzero"] < active["rows"]
    tv.dashboard(tmp_path)
    index = (tmp_path/"index.html").read_text()
    assert all(name in index for name in tv.REGISTRY)
    config = json.loads((tv.PROJECT/"reference.json").read_text())
    script = tv.PROJECT/"reference.pine"
    assert config["context"]["script_sha256"] == tv.sha(script)
    assert {case["name"] for case in config["cases"]} == set(CASES)
    for case in config["cases"]:
        columns = tv.calculate(case["name"], fixture(), case["params"])
        for name, plot in case["outputs"].items():
            assert name in columns and f'"{plot}"' in script.read_text()
    assert "tools/validation_pilot.py" in (tv.ROOT/"release-check.sh").read_text()


def test_boundary_no_relative_tolerance_precision_and_nan():
    a = pd.Series([0., 1e6, np.nan])
    b = pd.Series([1e-9, 1e6 + 1e-7, 0.])
    result = tv.compare(a, b, decimals=14)
    assert result["positions"] == [1, 2] and result["nan_differences"] == 1
    assert tv.compare(a, a, decimals=6)["status"] == "INSUFFICIENT_PRECISION"
    assert tv.compare(a, a)["status"] == "PRECISION_UNKNOWN"
    assert tv.compare(a, a, decimals=12)["status"] == "MATCH"
    assert tv.compare(a.iloc[2:], a.iloc[2:])["status"] == "NO_OVERLAP"
    with pytest.raises(ValueError):
        tv.compare(a, b.set_axis([1, 2, 3]))


def test_signal_shift_and_empty_signal():
    s = pd.Series([0., 1., 0.])
    assert tv.compare(s, s.shift(1, fill_value=0), exact=True)["positions"] == [1, 2]
    assert tv.compare(s, s+1e-12, exact=True)["differences"] == 3
    assert tv.compare(s*0, s*0, exact=True)["status"] == "NO_TRANSITION"


def test_repainting_and_confirmation_faults():
    data = fixture()
    peek = lambda bars: bars[["close"]].shift(-1)
    result = tv.timing(peek, data, peek(data), [100])
    assert [v[0] for v in result["failures"]] == ["prefix", "future"]
    expected = oracle(data)
    for field in ("top", "bottom"):
        assert expected[field].count() > 0
        assert tv.compare(expected[field], expected[field].shift(-2), decimals=16)["differences"] > 0


def test_csv_header_safety_and_fault_report(tmp_path):
    path = tmp_path/"export.csv"
    bars = fixture().iloc[:40].copy()
    bars.index.name = "time"
    bars["reference"] = bars.close.rolling(10).mean()
    bars.iloc[20, -1] += 1
    bars["second"] = 2.
    bars["blank"] = np.nan
    bars.to_csv(path, header=[*tv.BARS, "Plot", "Plot", ""])
    data = tv.read_export(path, "1h")
    assert list(data.columns)[-3:] == ["Plot", "Plot#2", "unnamed_9"]
    report = tv.dossier(tmp_path, data, dict(name="simple_moving_average", params={"length": 10},
                        outputs={"sma": "Plot"}, decimals=12), {"provider": "</script>"})
    assert report["outputs"]["sma"]["positions"] == [20]
    assert "sma" in (tmp_path/"differences.csv").read_text()
    assert "</script>" not in (tmp_path/"report.html").read_text().split("const el=")[0]
    with pytest.raises(ValueError):
        tv.read_export(path, "4h")


@pytest.mark.parametrize("kind", ["gap", "duplicate", "missing"])
def test_corrupt_candles(kind, tmp_path):
    p = tmp_path/"bad.csv"
    fixture(kind).to_csv(p, index_label="time")
    with pytest.raises(ValueError):
        tv.read_export(p)


@pytest.mark.parametrize("kind", ["up", "down", "ties", "flat", "jump", "zero_volume",
                                  "extreme", "duplicate", "missing", "short"])
def test_synthetic_windows(kind):
    data = fixture(kind)
    if kind == "short":
        with pytest.raises(ValueError):
            tv.calculate("simple_moving_average", data, {"length": 10})
        return
    actual = tv.calculate("simple_moving_average", data, {"length": 10})
    reference = data.close.rolling(10).apply(lambda x: sum(x)/10, raw=True)
    assert tv.compare(reference, actual.sma, decimals=16)["status"] == "MATCH"


def test_registry_snapshot_unchanged_by_report(tmp_path):
    before = tv.sha(tv.MANIFEST)
    data = fixture()
    tv.dossier(tmp_path, data, dict(name="simple_moving_average", params={"length": 10},
               outputs={"sma": "sma"}, decimals=16), {"provider": "oracle"}, reference=oracle(data))
    assert tv.sha(tv.MANIFEST) == before
    assert json.loads((tmp_path/"manifest.json").read_text())["baseline_manifest"] == before


def test_flat_zero_denominator_is_not_positive_evidence():
    flat = fixture("flat")
    values = tv.calculate("relative_strength_index", flat, {}).iloc[:, 0]
    assert values.isna().all()
    assert tv.compare(values, values, decimals=16)["status"] == "NO_OVERLAP"


def test_reject_malformed_or_ambiguous_inputs(tmp_path):
    p = tmp_path/"invalid.csv"
    for header, body in [
        ("time,open,high,low,close,Volume,volume", "2,3"),
        ("time,open,high,low,close,volume", "2,3"),
        ("time,open,high,low,close,volume", "inf"),
    ]:
        p.write_text(header+"\n1704067200,1,2,0,1,"+body+"\n1704070800,1,2,0,1,"+body+"\n")
        with pytest.raises(ValueError):
            tv.read_export(p)


def test_daily_export_and_confirmation_does_not_hide_failure(tmp_path):
    bars = fixture()
    path = tmp_path / "daily.csv"
    bars.index = pd.date_range("2020-01-01", periods=len(bars), freq="D")
    bars.to_csv(path, index_label="time")
    data = tv.read_export(path, "1d")
    assert data.attrs["date_only"] and data.index.tz is not None
    y = tv.calculate("double_macd_x", data, {})
    key = "long_trend_signal"
    data["event"] = y[key].shift(-2).where(y[key].shift(-2) == True, np.nan).astype(float)
    if not data["event"].count():
        data.iloc[10, -1] = 1
    spec = dict(name="double_macd_x", outputs={key: "event"}, presence=[key],
                confirmation_bars={key: 2})
    metric = tv.dossier(tmp_path, data, spec, {}, cuts=[120])["outputs"][key]
    assert metric["status"] == "FAIL" and metric["differences"] > 0
    assert metric["confirmation_diagnostic"]["bars"] == 2


def test_additional_plot_as_input(tmp_path):
    bars = fixture()
    bars["osc"] = np.arange(len(bars), dtype=float)
    bars["expected"] = bars.osc.rolling(10).mean()
    spec = dict(name="simple_moving_average", params={"length": 10}, inputs={"close": "osc"},
                outputs={"sma": "expected"}, decimals=12)
    result = tv.dossier(tmp_path, bars, spec, {})
    assert result["outputs"]["sma"]["status"] == "MATCH"


@pytest.mark.parametrize("profile", ["regression", "mathematical", "external"])
def test_profile_boundaries_and_exact_signals(profile):
    expected = pd.Series([0., 0., 1e6, -1e6, -1e6, np.nan])
    actual = pd.Series([1e-9, 1e-8, 1e6+1e-5, -1e6+1e-5, -1e6+2e-4, 0.])
    result = tv.compare(expected, actual, decimals=14, profile=profile)
    assert result["positions"] == ([4, 5] if profile == "external" else [1, 2, 3, 4, 5])
    assert result["profile"] == profile
    events = pd.Series([0., 1., -1.])
    exact = tv.compare(events, events + 1e-12, profile=profile, exact=True)
    assert exact["differences"] == 3 and exact["atol"] == exact["rtol"] == 0
    assert tv.compare(events, events, profile=profile)["status"] == "PRECISION_UNKNOWN"
    assert tv.compare(events, events, decimals=6, profile=profile)["status"] == "INSUFFICIENT_PRECISION"


def test_invalid_profile_and_protected_baseline():
    from tools.indicator_baselines import build_parser

    x = pd.Series([1.])
    with pytest.raises(ValueError, match="profile"):
        tv.compare(x, x, profile="unknown")
    parser = build_parser()
    assert parser.parse_args(["compare"]).profile == "regression"
    with pytest.raises(SystemExit):
        parser.parse_args(["compare", "--profile", "external"])


def test_timing_is_strict_for_declared_events_and_crossovers():
    bars = fixture()
    full = pd.DataFrame(1e6, index=bars.index, columns=["value", "event", "cross_over", "direction"])

    def changed(data):
        trial = full.iloc[:len(data)].copy()
        trial.iloc[0, 0] += 1e-6
        trial.iloc[1, 1:] += 1e-10
        return trial

    checks = tv.timing(changed, bars, full, [100], signals=["event"])
    assert checks["profile"] == "regression"
    assert len(checks["failures"]) == 8


def test_csv_profile_and_override(tmp_path, monkeypatch):
    bars = fixture()
    bars["reference"] = bars.close.rolling(10).mean() + 5e-9
    path = tmp_path / "input.csv"
    bars.to_csv(path, index_label="time")
    config = tmp_path / "settings.json"
    case = dict(name="simple_moving_average", params={"length": 10},
                outputs={"sma": "reference"}, decimals=12)
    settings = dict(batch="wave", cases=[case])
    args = ["validate_tradingview", str(path), "--config", str(config), "--output", str(tmp_path)]
    for requested, override, expected, code in [
        (None, [], "external", 0),
        ("mathematical", [], "mathematical", 1),
        ("external", ["--profile", "regression"], "regression", 1),
    ]:
        if requested:
            settings["profile"] = requested
        config.write_text(json.dumps(settings))
        monkeypatch.setattr("sys.argv", args + override)
        assert tv.main() == code
        report = tmp_path / "wave" / case["name"]
        meta = json.loads((report / "manifest.json").read_text())
        assert meta["profile"] == expected
        assert meta["timing"]["profile"] == "regression"
        assert meta["rtol"] == (1e-10 if expected == "external" else 0)
        assert meta["outputs"]["sma"]["profile"] == expected
        assert expected in (tmp_path / "index.html").read_text()
