"""Independent scalar reference, availability and interface contracts for SQZMOM."""
import numpy as np
import pandas as pd
import pytest

import bamboo_ta as bta
from tools.indicator_baselines import deterministic_ohlcv
from tools.validate_tradingview import compare
from tools.squeeze_reference import COLUMNS, reference


@pytest.mark.parametrize("options", [{}, dict(bb_length=11, kc_length=7, bb_mult=1.1,
                                            kc_mult=1.2, use_true_range=False)])
def test_independent_calculation(options):
    bars = deterministic_ohlcv().iloc[:240]
    expected = reference(bars, **options)
    actual = bta.squeeze_momentum(bars.high, bars.low, bars.close, **options)
    assert list(actual) == COLUMNS
    for key in COLUMNS:
        result = compare(expected[key], actual[key], profile="mathematical",
                         decimals=16, exact=key != "sqzmom")
        assert result["differences"] == 0 and result["compared"] > 0
    assert (actual.iloc[:, 1:].sum(axis=1) == 1).all()
    assert actual.sqzmom.first_valid_index() == bars.index[2 * options.get("kc_length", 20) - 2]


def test_warmup_and_ties():
    c = pd.Series([5.] * 42)
    out = bta.squeeze_momentum(c+1, c-1, c)
    assert out.squeeze_neutral.iloc[:20].all() and out.squeeze_on.iloc[20:].all()
    assert out.sqzmom.iloc[:38].isna().all() and out.sqzmom.iloc[38:].eq(0).all()
    assert bta.squeeze_momentum(c, c, c).squeeze_neutral.all()
    assert bta.squeeze_momentum(c+1, c-1, c, use_true_range=False).squeeze_on.iloc[19]
    assert bta.squeeze_momentum(c, c, c, kc_length=1).sqzmom.eq(0).all()
    assert bta.squeeze_momentum(c[:19], c[:19], c[:19]) is None
    # Constant channel width, alternating closes, population sigma = 1.
    price = pd.Series([4., 6.] * 21)
    assert bta.squeeze_momentum(price, price, price, kc_mult=0.9).squeeze_off.iloc[-1]
    assert bta.squeeze_momentum(price, price, price, kc_mult=0.9, bb_mult=1.5).squeeze_on.iloc[-1]


def test_contract_and_causality():
    bars = deterministic_ohlcv().iloc[:120].copy()
    bars.index = pd.date_range("2024", periods=60, freq="h", tz="UTC").repeat(2)
    bars = bars[["open", "high", "low", "close", "volume"]].astype("Float64")
    bars.iloc[50, 3] = pd.NA
    before = bars.copy()
    actual = bta.squeeze_momentum(bars.high, bars.low, bars.close, lookahead=False)
    assert actual.sqzmom.iloc[50:89].isna().all() and pd.notna(actual.sqzmom.iloc[89])
    shifted = bars.bta.squeeze_momentum(prefix="a", offset=1, fillna=-8)
    pd.testing.assert_frame_equal(shifted, actual.shift().fillna(-8).add_prefix("a_"))
    for sample in [bars.iloc[:95].copy(), bars.copy()]:
        sample.iloc[95:] *= 3
        pd.testing.assert_frame_equal(sample.bta.squeeze_momentum().iloc[:95], actual.iloc[:95])
    pd.testing.assert_frame_equal(bars, before)
    with pytest.raises(ValueError):
        bta.squeeze_momentum(bars.high, bars.low[::-1], bars.close)


def test_pipeline():
    bars = deterministic_ohlcv().iloc[:100]
    pipe = bta.IndicatorPipeline(lookahead=False)
    for window in (10, 20):
        pipe.add("squeeze_momentum", kc_length=window, prefix=f"k{window}")
    result = pipe.run(bars.copy(), show_progress=False)
    for window in (10, 20):
        expected = bars.bta.squeeze_momentum(kc_length=window, prefix=f"k{window}")
        pd.testing.assert_frame_equal(result[expected.columns], expected)


@pytest.mark.parametrize("params", [dict(bb_length=0), dict(kc_length=1.5), dict(bb_mult=-1),
                                    dict(kc_mult=np.inf), dict(use_true_range="false")])
def test_bad_parameters(params):
    c = pd.Series(range(50))
    with pytest.raises(ValueError):
        bta.squeeze_momentum(c, c, c, **params)
