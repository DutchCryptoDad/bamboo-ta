from __future__ import annotations

import warnings

import pandas as pd
from scipy import stats

import bamboo_ta as bta
from tools.indicator_baselines import deterministic_ohlcv


def test_gk_prepare_transitions_are_boolean_and_warning_free() -> None:
    """Protect exact prepare/warn transitions across pandas 2 and pandas 3."""
    index = pd.date_range("2024-01-01", periods=16, name="date")
    close = pd.Series(
        [10, 10, 10, 10, 14, 16, 18, 18, 10, 7, 5, 5, 11, 14, 17, 17],
        index=index,
        dtype=float,
        name="close",
    )
    high = close + 0.25
    low = close - 0.25

    with warnings.catch_warnings():
        warnings.simplefilter("error", (FutureWarning, DeprecationWarning))
        result = bta.gk_trend_ribbon_spring_and_prepare_hud(
            high,
            low,
            close,
            length=2,
            multiplier=0.25,
            atr_length=1,
            confirm_bars=1,
        )

    suffix = "2_0.25_1_1"
    prepare_buy = result[f"gk_prepare_buy_{suffix}"].astype(bool)
    prepare_sell = result[f"gk_prepare_sell_{suffix}"].astype(bool)
    warn_buy = result[f"gk_warn_buy_{suffix}"].astype(bool)
    warn_sell = result[f"gk_warn_sell_{suffix}"].astype(bool)

    expected_warn_buy = prepare_buy & ~prepare_buy.shift(1, fill_value=False)
    expected_warn_sell = prepare_sell & ~prepare_sell.shift(1, fill_value=False)
    pd.testing.assert_series_equal(warn_buy, expected_warn_buy, check_names=False)
    pd.testing.assert_series_equal(warn_sell, expected_warn_sell, check_names=False)
    assert list(result.index[warn_buy]) == [index[5], index[13]]
    assert list(result.index[warn_sell]) == [index[9]]


def test_kurtosis_uses_the_stable_unbiased_fisher_estimator() -> None:
    close = deterministic_ohlcv(96)["close"]
    result = bta.kurtosis(close, length=30)
    expected = close.rolling(30).apply(
        lambda values: stats.kurtosis(values, fisher=True, bias=False),
        raw=True,
    )
    pd.testing.assert_series_equal(
        result,
        expected.rename("kurtosis"),
        rtol=0,
        atol=1e-12,
    )


def test_drop_na_preserves_contiguous_range_index_type() -> None:
    frame = pd.DataFrame(
        {"close": [0.0, 1.0, 2.0, 3.0], "volume": [1.0, 1.0, 1.0, 1.0]}
    )
    result = bta.drop_na(frame)
    assert isinstance(result.index, pd.RangeIndex)
    assert result.index.equals(pd.RangeIndex(1, 4))


def test_btc_cycle_uses_explicit_timedelta_units() -> None:
    close = deterministic_ohlcv(32)["close"]
    with warnings.catch_warnings():
        warnings.simplefilter("error", (FutureWarning, DeprecationWarning))
        result = bta.btc_macro_bull_bear_cycles(
            close,
            close + 1.0,
            close - 1.0,
            close,
        )
    assert len(result) == len(close)
