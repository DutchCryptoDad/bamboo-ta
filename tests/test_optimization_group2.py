"""Calculation contracts for the second 202612 optimization group."""

import numpy as np
import pandas as pd
import pytest

import bamboo_ta as bta


@pytest.mark.parametrize("length,signal", [(1, "sma"), (3, "ema"), (11, "sma")])
def test_regression_endpoints_match_polyfit(length: int, signal: str) -> None:
    close = pd.Series(40_000 + np.sin(np.arange(40)))
    close.iloc[14] = np.nan
    inputs = [close - 1, close + 2, close - 2, close]
    actual = bta.linear_regression_candles(
        *inputs, length=length, signal_length=3, signal_type=signal
    )

    def endpoint(window: np.ndarray) -> float:
        if length == 1:
            return np.nan
        slope, intercept = np.polyfit(np.arange(length), window, 1)
        return intercept + slope * (length - 1)

    expected = pd.DataFrame(
        {
            f"lrc_{name}": series.rolling(length).apply(endpoint, raw=True)
            for name, series in zip(("open", "high", "low", "close"), inputs)
        }
    )
    fitted = expected["lrc_close"]
    expected["lrc_signal"] = (
        fitted.ewm(span=3, adjust=False).mean() if signal == "ema" else fitted.rolling(3).mean()
    )
    pd.testing.assert_frame_equal(actual, expected, check_exact=True)


def test_partial_geometric_windows() -> None:
    close = pd.Series([3.0, 8.0, np.nan, 0.0, -1.0, 3.0, 8.0])
    ordinary = bta.geometric_mean(close, length=2, min_periods=1)
    logged = bta.log_geometric_mean(close, length=2, min_periods=1)
    for result, first, pair in [(ordinary, 3, np.sqrt(24)), (logged, 0, 5)]:
        expected = [first, pair, np.nan if first else 2, 0, np.nan, np.nan, pair]
        np.testing.assert_allclose(result, expected, rtol=0, atol=1e-9)


def test_pivot_confirmation_ties_and_reversals() -> None:
    close = pd.Series([1.0, 4, 2, 1, 6, 6, 1, 3, 7, 2])
    result = bta.pivot_point_supertrend(
        close + 1, close - 1, close, prd=1, atr_period=2, factor=0.5
    )
    # A high needs a lower neighbor on each side. The two sixes tie.
    np.testing.assert_equal(result.resistance.to_numpy(), [np.nan] * 2 + [5.0] * 7 + [8.0])
    np.testing.assert_equal(result.support.to_numpy(), [np.nan] * 4 + [0.0] * 6)
    assert result.index[result.buy_signal].tolist() == [5, 8]
    assert result.index[result.sell_signal].tolist() == [3, 6]
    np.testing.assert_allclose(
        result.supertrend.iloc[2:6],
        [3.5, 6.25, 5.458333333, 1.770833333],
        rtol=0,
        atol=1e-9,
    )
