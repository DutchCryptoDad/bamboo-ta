"""Cross-check all added names on data distinct from the numerical reference candles."""

import gzip
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import bamboo_ta as bta
from bamboo_ta import start_here
from bamboo_ta.research._examples import example
from bamboo_ta.testing import public_indicators
from tools.indicator_baselines import build_call_plan
from tools.research_baselines import REFERENCE, compare, record

STUDIES = sorted([*bta.analytics.__all__, *bta.pine_studies.__all__])
TOOLS = sorted(bta.research.__all__)


def test_road_registry_and_browser():
    assert len(STUDIES) == len(set(STUDIES)) == 280
    assert len(TOOLS) == len(set(TOOLS)) == 132
    assert not set(TOOLS).intersection(public_indicators())
    assert len(public_indicators()) + len(TOOLS) == 1001
    assert "research" in start_here._discover_categories()
    assert start_here._discover_indicators("research") == TOOLS
    for name in TOOLS:
        assert start_here._resolve_indicator("research", name) is getattr(bta.research, name)
        assert start_here._load_indicator_doc("research", name).strip()
    for name in STUDIES:
        fn = getattr(bta, name)
        assert fn is start_here._resolve_indicator(fn.__module__.split(".")[1], name)


@pytest.fixture(scope="module")
def expected():
    return json.loads(gzip.decompress(REFERENCE.read_bytes()))


@pytest.mark.parametrize("name", TOOLS)
def test_research_profiles(name, expected):
    for i in (0, 1):
        key = f"{name}/{i}"
        compare(expected[key], record(name, bool(i)), key)


def test_separate_offline_results_and_unknown_inputs():
    frame = example("ohlcv_integrity")["data"]
    pd.testing.assert_frame_equal(
        frame.bta.research("ohlcv_integrity"), bta.research.ohlcv_integrity(frame)
    )
    with pytest.raises(ValueError):
        frame.bta.research("__dict__")
    with pytest.raises(ValueError):
        bta.research.run_many({"invalid": ("getattr", {})})
    with pytest.raises(TypeError):
        bta.research.run_many({"missing": ("profit_factor", {})})
    with pytest.raises(ValueError):
        bta.IndicatorPipeline().add("profit_factor")


@pytest.fixture(scope="module")
def candles():
    path = Path(bta.__file__).parent / "data/BTC_USDT-1d.json"
    frame = pd.DataFrame(
        json.loads(path.read_text())[-402:-1],
        columns=["date", "open", "high", "low", "close", "volume"],
    )
    frame.index = pd.to_datetime(frame.pop("date"), unit="ms", utc=True)
    return frame


@pytest.mark.parametrize("name", STUDIES)
def test_history_and_explicit_routes(name, candles):
    fn = getattr(bta, name)

    def calculate(data):
        plan = build_call_plan(fn, data)
        assert plan.interface_bindable, plan.interface_skip_reason
        return fn(*plan.args, **plan.kwargs, lookahead=False)

    original = candles.copy()
    result = calculate(candles)
    assert result.index.equals(candles.index)
    assert not np.isinf(result.to_numpy(dtype=float)).any()
    pd.testing.assert_frame_equal(
        pd.DataFrame(calculate(candles.iloc[:311])),
        pd.DataFrame(result.iloc[:311]),
        atol=1e-9,
        rtol=0,
    )
    # Offset, prefix and fill are applied exactly once, in the same order on both paths.
    kwargs = build_call_plan(fn, candles).additional_markets
    configs = dict(offset=2, prefix="sample", fillna=-33, lookahead=False, **kwargs)
    via_frame = getattr(candles.bta, name)(**configs)
    expected = result.shift(2).fillna(-33)
    if isinstance(expected, pd.Series):
        expected = expected.rename("sample_" + result.name)
    else:
        expected = expected.add_prefix("sample_")
    pd.testing.assert_frame_equal(pd.DataFrame(via_frame), pd.DataFrame(expected), check_exact=True)
    with pytest.raises(ValueError):
        getattr(candles.bta, name)(offset=-1, lookahead=False, **kwargs)
    pd.testing.assert_frame_equal(original, candles)


def test_reversal_zscore_is_continuous_but_event_flags_are_exact(candles):
    from tools.validate_tradingview import discrete

    z = bta.return_reversal_score(candles.close)
    assert (z.dropna() % 1 != 0).any()
    assert not discrete("return_reversal_score", z)
    assert discrete("return_reversal_score", z.gt(1).astype(int))
    assert discrete("price_reversal", z.gt(1).astype(float))


def test_research_cli_and_isolated_inputs(capsys):
    from bamboo_ta.test_indicators import main

    assert main(["research.expected_shortfall"]) == 0
    assert "synthetic inputs" in capsys.readouterr().out
    assert main(["research.__dict__"]) == 2
    inputs = bta.research.example("expected_shortfall")
    inputs["returns"].iloc[:] = 0
    assert bta.research.example("expected_shortfall")["returns"].ne(0).any()
