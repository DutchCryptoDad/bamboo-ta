"""Protect V3 evidence boundaries without requiring a runtime dependency."""

import pytest

from tools import validation_engine_pilot as engine
from tools import validate_tradingview as tv
from tools.validation_pilot import ANALYTICAL, fixture, signal_wave


def test_engine_pilot_requires_all_labels_and_is_isolated():
    assert len(ANALYTICAL) == 10
    assert sum(len(mapping) for _, mapping in ANALYTICAL.values()) == 43
    assert len(engine.LABELS) == 44  # MACD is shared, plus two transport controls.
    source = engine.STUDY.read_text()
    assert "from pynecore.lib" in source
    assert not any(name in source for name in ("bamboo_ta", "tools.", "pandas", "numpy"))


@pytest.mark.parametrize("column", ["precision", "input_close"])
def test_reference_does_not_accept_rounded_transport(monkeypatch, column):
    bars = fixture()
    packet = bars[["close"]].rename(columns={"close": "input_close"})
    packet["precision"] = 1.23456789012345
    packet.loc[packet.index[-1], column] += 1e-10
    monkeypatch.setattr(engine.pine, "execute", lambda *args, **kwargs: packet)
    with pytest.raises(ValueError, match="transport"):
        engine.engine_output(bars, engine.PYTHON)


def test_reference_timing_leak_blocks_promotion(tmp_path):
    bars = fixture()
    name = "simple_moving_average"
    params, mapping = ANALYTICAL[name]
    spec = dict(name=name, params=params, outputs=mapping, decimals=16)
    reference = bars[["close"]].rolling(10).mean().rename(columns={"close": "sma"})
    tv.dossier(
        tmp_path / "analytical" / name,
        bars,
        spec,
        dict(provider="Independent formula", oracle="a" * 64),
        reference=reference,
        profile="mathematical",
    )

    def leaking(data):
        result = reference.loc[data.index].copy()
        if len(data) < len(bars):
            result.iloc[-1, 0] += 1
        return result

    result = engine.score(tmp_path, name, bars, leaking)
    assert result["engine_status"] == result["status"] == "FAIL"
    assert result["level"] != "V3"


@pytest.mark.skipif(
    not engine.PYTHON.is_file(), reason="Optional isolated PyneCore interpreter absent"
)
def test_real_pynecore_all_pilot_outputs():
    for active, bars in [(False, fixture()), (True, signal_wave())]:
        reference = engine.engine_output(bars, engine.PYTHON)
        for name, (params, outputs) in ANALYTICAL.items():
            if (name == "double_macd_x") != active:
                continue
            actual = tv.calculate(name, bars, params)
            assert set(actual) == set(outputs)
            if name == "macd":
                # A continuous EMA is compared numerically, the crossings on exact bars.
                spread = actual["MACD_12_26_9"] - actual["MACDs_12_26_9"]
                expected = reference.macd - reference.macd_signal
                for sign in (-1, 1):
                    observed = (sign * spread > 0) & (sign * spread.shift() <= 0)
                    events = (sign * expected > 0) & (sign * expected.shift() <= 0)
                    assert events.any() and observed.equals(events)
            for column, label in outputs.items():
                metric = tv.compare(
                    reference[label],
                    actual[column],
                    profile="external",
                    exact=tv.discrete(column, actual[column]),
                    decimals=12,
                )
                assert metric["status"] == "MATCH", (name, column, metric)


def test_macd_signal_line_is_continuous_but_trade_flags_are_exact():
    assert "macd_signal" not in engine.SIGNALS
    for name, (params, outputs) in ANALYTICAL.items():
        bars = signal_wave() if name == "double_macd_x" else fixture()
        actual = tv.calculate(name, bars, params)
        for key, label in outputs.items():
            assert (label in engine.SIGNALS) == tv.discrete(key, actual[key]), key


def test_native_reference_mapping():
    import json
    from tools.validation_pilot import CASES

    config = json.loads((tv.PROJECT / "reference.json").read_text())
    script = tv.PROJECT / "reference.pine"
    assert config["context"]["script_sha256"] == tv.sha(script)
    assert {case["name"] for case in config["cases"]} == set(CASES)
    for case in config["cases"]:
        columns = tv.calculate(case["name"], fixture(), case["params"])
        for name, plot in case["outputs"].items():
            assert name in columns and f'"{plot}"' in script.read_text()
