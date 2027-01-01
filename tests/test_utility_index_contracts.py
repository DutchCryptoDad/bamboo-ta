"""Reproduce the two DataFrame index failures independently of the frozen corpus."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import bamboo_ta as bta


@pytest.fixture(scope="module")
def candles() -> pd.DataFrame:
    frame = pd.read_json(Path("bamboo_ta/data/BTC_USDT-1d.json")).iloc[:850].copy()
    frame.columns = ["date", "open", "high", "low", "close", "volume"]
    return frame


def leledc(frame: pd.DataFrame) -> pd.DataFrame:
    return bta.populate_leledc_major_minor(
        frame, np.full(len(frame), 6), np.full(len(frame), 5), maj_len=30, min_len=5
    )


@pytest.mark.parametrize("indicator", [bta.pump_dump_protection, leledc])
@pytest.mark.parametrize(
    "index",
    [
        pd.RangeIndex(850, name="row"),
        pd.date_range("2024-01-01", periods=850, freq="5min", name="date"),
        pd.date_range("2024-01-01", periods=850, freq="5min", tz="UTC", name="date"),
        pd.Index(1000 + 3 * np.arange(850), name="id"),
        pd.Index(np.arange(849, -1, -1), name="descending"),
        pd.Index(np.arange(850) // 2, name="duplicate"),
        pd.Index([f"bar-{i}" for i in range(850)], name="label"),
    ],
    ids=["range", "time", "utc", "gaps", "reversed", "duplicates", "text"],
)
def test_same_candles_same_results(candles, index, indicator):
    expected = indicator(candles).set_axis(index)
    frame = candles.set_axis(index)
    before = frame.copy(deep=True)
    result = indicator(frame)
    pd.testing.assert_frame_equal(frame, before, check_exact=True)
    pd.testing.assert_frame_equal(result, expected, check_exact=True, check_index_type=True)
    if indicator is bta.pump_dump_protection:
        assert result["rsi"].count() == 837
    else:
        assert result["leledc_major"].notna().any()
        assert result["leledc_minor"].ne(0).any()


def test_pump_dump_simple_window_and_volume_only_warning():
    # Three changes per window, with the initial undefined change counted as zero.
    frame = pd.DataFrame(
        {"close": [10.0, 12.0, 11.0, 14.0, 13.0, 12.0], "volume": [1.0, 1.0, 10.0, 1.0, 1.0, 1.0]},
        index=pd.Index([8, 3, 3, 1, 0, 5], name="bar"),
    )
    result = bta.pump_dump_protection(
        frame,
        rsi_period=3,
        short_volume_window=1,
        long_volume_window=3,
        volume_warn_threshold=2,
    )
    expected = pd.DataFrame(
        {
            "volume_mean_short": [1.0, 1.0, 10.0, 1.0, 1.0, 1.0],
            "volume_mean_long": [np.nan, np.nan, 4.0, 4.0, 4.0, 1.0],
            "volume_change_percentage": [np.nan, np.nan, 2.5, 0.25, 0.25, 1.0],
            "rsi": [np.nan, np.nan, 200 / 3, 500 / 6, 60.0, 60.0],
            "pnd_volume_warn": [0, 0, -1, 0, 0, 0],
        },
        index=frame.index,
    )
    pd.testing.assert_frame_equal(result, expected, atol=1e-9, rtol=0)


def test_leledc_extremes_persistence_and_first_complete_window():
    # At bar 2 a bearish candle sets a high. At bar 4 a bullish candle sets a low.
    frame = pd.DataFrame(
        {
            "open": [10.0, 12.0, 14.0, 12.0, 7.0, 8.0],
            "high": [11.0, 13.0, 15.0, 13.0, 9.0, 10.0],
            "low": [9.0, 10.0, 12.0, 10.0, 6.0, 7.0],
            "close": [10.0, 11.0, 13.0, 11.0, 8.0, 9.0],
            "leledc_major": [99] * 6,
            "leledc_minor": [99] * 6,
        },
        index=pd.Index([7, 3, 3, 9, 0, 1], name="bar"),
    )
    before = frame.copy(deep=True)
    quality = np.zeros(6)
    result = bta.populate_leledc_major_minor(frame, quality, quality, 2, 2)
    expected = pd.DataFrame(
        {
            "leledc_major": [np.nan, np.nan, 1.0, 1.0, -1.0, -1.0],
            "leledc_minor": [0, 0, -1, 0, 1, 0],
        },
        index=frame.index,
    )
    pd.testing.assert_frame_equal(result, expected, check_exact=True)
    pd.testing.assert_frame_equal(frame, before, check_exact=True)
    for n in range(1, len(frame) + 1):
        prefix = bta.populate_leledc_major_minor(frame.iloc[:n], quality[:n], quality[:n], 2, 2)
        pd.testing.assert_frame_equal(prefix, expected.iloc[:n], check_exact=True)


def test_leledc_short_history_does_not_wrap_or_borrow_future_rows():
    frame = pd.DataFrame(
        {
            "open": [1.0, 3.0, 4.0],
            "close": [1.0, 2.0, 3.0],
            "high": [2.0, 4.0, 5.0],
            "low": [0.0, 1.0, 2.0],
        }
    )
    quality = np.zeros(len(frame))
    result = bta.populate_leledc_major_minor(frame, quality, quality, 5, 5)
    assert result.leledc_major.isna().all()
    assert result.leledc_minor.eq(0).all()
