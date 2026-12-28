"""Public contracts and independent mathematical checks for archive batch 001."""
import inspect
import json

import numpy as np
import pandas as pd
import pytest

import bamboo_ta as bta
from bamboo_ta.testing import SeriesAlignmentError
from tools.expansion_reference import CASES, reference
from tools.validate_expansion_001 import PROJECT, market
from tools.validate_tradingview import compare


def test_source_versions_and_defaults():
    sources = json.loads((PROJECT/"sources.json").read_text())
    assert set(sources) == set(CASES)
    for name, (_, defaults, _) in CASES.items():
        assert sources[name]["license"] == "MPL-2.0"
        assert len(bytes.fromhex(sources[name]["sha256"])) == 32
        params = inspect.signature(getattr(bta, name)).parameters
        assert {k: params[k].default for k in defaults} == defaults


@pytest.mark.parametrize("name", CASES)
@pytest.mark.parametrize("alt", [False, True])
def test_closed_bar_calculation(name, alt):
    bars = market()
    labels, _, alternate = CASES[name]
    params = alternate if alt else {}
    expected = reference(bars, name, alt)
    actual = getattr(bars.bta, name)(lookahead=False, **params)
    assert list(actual) == labels
    for key in labels:
        check = compare(expected[key], actual[key], profile="mathematical", new_indicator=True,
                        exact=key.endswith("_signal"), decimals=16)
        assert check["status"] == "MATCH", check
    for end in (80, 175, 319):
        changed = bars.copy()
        changed.iloc[end:] *= 3
        for data in (bars.iloc[:end], changed):
            pd.testing.assert_frame_equal(getattr(data.bta, name)(**params).iloc[:end],
                                          actual.iloc[:end], check_exact=True)


@pytest.mark.parametrize("name", CASES)
def test_interfaces(name):
    bars = market().iloc[:120].astype("Float64")
    bars.index = bars.index[:60].repeat(2)
    bars.iloc[70, :] = pd.NA
    before = bars.copy()
    function = getattr(bta, name)
    args = [bars[k.rstrip("_")] for k in inspect.signature(function).parameters
            if k.rstrip("_") in bars]
    assert function(*(x[:0] for x in args)) is None
    if len(args) > 1:
        with pytest.raises(SeriesAlignmentError):
            function(args[0][::-1], *args[1:])
    actual = function(*args)
    assert actual.index.equals(bars.index)
    assert not np.isinf(actual.to_numpy()).any()
    method = getattr(bars.bta, name)
    pd.testing.assert_frame_equal(method(prefix="a", offset=1, fillna=-8),
                                  actual.shift().fillna(-8).add_prefix("a_"))
    pipe = bta.IndicatorPipeline(lookahead=False)
    pipe.add(name, prefix="a").add(name, prefix="b", **CASES[name][2])
    frame = pipe.run(bars.copy(), show_progress=False)
    for prefix, params in [("a", {}), ("b", CASES[name][2])]:
        expected = method(prefix=prefix, **params)
        pd.testing.assert_frame_equal(frame[expected.columns], expected)
    pd.testing.assert_frame_equal(bars, before)
    for key, default in CASES[name][1].items():
        with pytest.raises(ValueError):
            method(**{key: 0 if isinstance(default, int) else np.inf})


def test_atr_ties_and_bounds():
    c = pd.Series([3.] * 70)
    ranks = bta.atr_percentile_rank(c+1, c-1, c)
    assert ranks.atr_rank.first_valid_index() == 50
    assert ranks.atr_rank.iloc[50] == 82
    assert ranks.atr_rank.iloc[54] == 90 and pd.isna(ranks.atr_rank_high.iloc[54])
    assert ranks.atr_rank.iloc[59] == 100
    assert ranks.atr_rank_low.isna().all()
    stops = bta.chandelier_exit(c+1, c-1, c)
    assert stops.iloc[:21].isna().all().all()
    assert stops.iloc[21].tolist() == [-2., 8.]
    assert bta.chandelier_exit(c, c, c, period=1).eq(3).all().all()


def test_zero_ranges_and_candle_direction():
    c = pd.Series([4.] * 60)
    assert bta.bollinger_bands_percent_b(c).bb_percent_b.isna().all()
    assert bta.bollinger_bands_percent_b(c * 0).isna().all().all()
    zero = bta.schwager_volatility_ratio(c, c, c)
    assert zero.schwager_ratio.isna().all()
    assert not zero[["buy_signal", "sell_signal"]].any().any()
    assert bta.cumulative_volume_delta(c, c, c, c, c).isna().all().all()
    assert bta.cumulative_volume_delta(c, c+1, c-1, c, c*0).eq(0).all().all()
    close = pd.Series([5., 3., 4., 4.])
    flow = bta.cumulative_volume_delta(c[:4], c[:4]+1, c[:4]-1, close, c[:4], length=1)
    assert flow.cvd.tolist() == [2., -2., 0., 0.]


def test_crossings_at_equality_and_anchor():
    # Row 5 anchors both extremes while the ratio crosses 0.6 twice.
    c = pd.Series([5.] * 7 + [6., 5., 4.])
    h = pd.Series([10.] * 6 + [8., 9., 8., 7.])
    l = pd.Series([0.] * 6 + [2., 1., 2., 3.])
    r = bta.schwager_volatility_ratio(h, l, c, period=6, threshold=0.6)
    assert r.schwager_ratio.iloc[6:].tolist() == [0.6, 0.8, 0.6, 0.4]
    assert r.buy_signal.iloc[6:].tolist() == [0, 1, 0, 0]
    assert r.sell_signal.iloc[6:].tolist() == [0, 0, 0, 1]
    # The close just outside the two-bar window supplies the upper extreme.
    c = pd.Series([20., 5., 5.])
    anchor = bta.schwager_volatility_ratio(c+1, c-1, c, period=2)
    assert anchor.schwager_ratio.iloc[2] == 2 / 16
