"""Regression cases for the library-wide 202612 performance changes."""

import numpy as np
import pandas as pd
import pytest

import bamboo_ta as bta
from bamboo_ta._rolling import _rolling_mad, _rolling_wma
from bamboo_ta.volume.price_volume_stochastic_divergence import _percentrank


def test_block_boundary_and_missing_windows() -> None:
    length = 65
    values = pd.Series(42000 + np.sin(np.arange(8400)), name="price")
    values.iloc[[17, 4031, 8100]] = [np.nan, np.inf, -np.inf]
    values.index = np.arange(len(values)) // 2
    expected = values.rolling(length).apply(
        lambda window: np.abs(window - window.mean()).mean(), raw=True
    )
    pd.testing.assert_series_equal(_rolling_mad(values, length), expected, check_exact=True)


@pytest.mark.parametrize("length", [2, 9, 30])
def test_weighted_average_rounding(length: int) -> None:
    values = pd.Series(40000 + np.cos(np.arange(121)))
    weights = np.arange(1, length + 1, dtype=float)
    expected = values.rolling(length).apply(
        lambda window: np.dot(window, weights) / weights.sum(), raw=True
    )
    pd.testing.assert_series_equal(_rolling_wma(values, length), expected, check_exact=True)


def test_percent_rank_excludes_ties_and_requires_complete_window() -> None:
    values = pd.Series([1.0, 3.0, 3.0, 3.0, np.nan, 2.0, 3.0, 4.0, 5.0])
    expected = [np.nan] * 3 + [100 / 3] + [np.nan] * 4 + [100.0]
    np.testing.assert_allclose(_percentrank(values, 3), expected, rtol=0, atol=1e-9)


def test_correlation_matches_individual_windows() -> None:
    close = pd.Series(np.sin(np.arange(110)) + 50_000)
    close.iloc[20:40] = 4
    close.iloc[70] = np.nan
    with np.errstate(invalid="ignore", divide="ignore"):
        expected = close.rolling(12).apply(
            lambda row: np.corrcoef(np.arange(12), row)[0, 1], raw=True
        )
    actual = bta.correlation_trend_indicator(close, length=12)
    np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-9)


def test_constant_plateau_has_no_confirmed_pivot() -> None:
    values = pd.Series(np.ones(250))
    result = bta.volumatic_variable_index_dynamic_average(
        values, values + 1, values - 1, values, values, pivot_left_bars=2, pivot_right_bars=3
    )
    for name in ("pivot_high", "pivot_low"):
        assert not result[name].any()


def test_stop_levels_include_current_bar_and_keep_repeated_entry() -> None:
    frame = pd.DataFrame(
        {
            "trade_signal": ["no_trade", "long_trade", "long_trade", "short_trade"],
            "close": [11.0, 10.0, 12.0, 13.0],
            "low": [9.0, 7.0, 6.0, 12.0],
            "high": [12.0, 11.0, 14.0, 16.0],
        }
    )
    result = bta.calculate_stop_loss_take_profit(frame, lookback_period=1)
    assert result.stop_loss.iloc[1:].tolist() == [7.0, 7.0, 16.0]
    assert result.take_profit.iloc[1:].tolist() == [16.0, 16.0, 7.0]


def test_exhaustion_candles_nondefault_window() -> None:
    frame = pd.DataFrame({"close": [1.0, 2.0, 2.0, 3.0, 3.0, 3.0, 1.0]})
    major, minor = bta.exhaustion_candles(frame, window=4)
    np.testing.assert_equal(major, [0, 3, 3, 4, 6, 0, 9])
    np.testing.assert_equal(minor, major)
