"""Public candle functions must keep row identity across pandas input types."""

import numpy as np
import pandas as pd
import pytest

import bamboo_ta as ta
from bamboo_ta._options import NON_CANDLE
from tools.indicator_baselines import build_call_plan, deterministic_ohlcv, public_indicators


@pytest.mark.parametrize(
    "index",
    [
        pd.date_range("2020", periods=4, tz="UTC", name="date"),
        pd.Index([9, 3, 3, 7], name="id"),
    ],
)
def test_positional_utilities(index):
    bars = pd.DataFrame(
        dict(
            low=[1.0, 3.0, 5.0, 4.0],
            high=[7.0, 8.0, 10.0, 9.0],
            close=[6.0, 6.0, 7.0, 8.0],
            trade_signal=["no_trade", "no_trade", "long_trade", "short_trade"],
        ),
        index=index,
    )
    before = bars.copy()
    for mode in (None, False):
        out = ta.calculate_stop_loss_take_profit(bars, lookback_period=1, lookahead=mode)
        pd.testing.assert_index_equal(out.index, index)
        np.testing.assert_equal(out.stop_loss.to_numpy(), [np.nan, np.nan, 3.0, 10.0])
        np.testing.assert_equal(out.take_profit.to_numpy(), [np.nan, np.nan, 15.0, 4.0])
    for method, expected in [("min", bars.low), ("max", bars.high)]:
        actual = ta.get_min_max(bars.low, bars.high, method)
        pd.testing.assert_series_equal(actual, expected.rename(None))
    pd.testing.assert_frame_equal(bars, before)


def test_nullable_missing_values():
    prices = pd.Series([1.0, pd.NA, 4.0], dtype="Float64")
    expected = pd.Series([1.0, np.nan, 4.0])
    pd.testing.assert_series_equal(ta.get_min_max(prices, prices), expected)


def test_duplicate_time_projection():
    bars = deterministic_ohlcv().iloc[:120].copy()
    bars.index = pd.date_range("2020", periods=60, freq="D", tz="UTC").repeat(2)
    for freq in (None, "1d", "D"):
        history, future = ta.ichimoku_cloud(bars.high, bars.low, bars.close, freq=freq)
        pd.testing.assert_index_equal(history.index, bars.index)
        assert future.index[0] == bars.index[-1] + pd.Timedelta(days=1)


@pytest.mark.parametrize("name", sorted(public_indicators().keys() - NON_CANDLE))
def test_public_candle_inputs(name):
    timed = name in {
        "opening_range",
        "previous_session_levels",
        "session_return",
        "overnight_return",
        "session_gap_fill",
        "session_range_percentile",
        "session_volume_curve",
        "intraday_seasonality",
        "weekday_return_profile",
        "hour_of_week_volatility",
        "session_close_location",
        "time_to_session_extreme",
        "lomb_scargle_period",
    }
    frame = deterministic_ohlcv()
    func = public_indicators()[name]
    plan = build_call_plan(func, frame)
    for variant in ("utc", "duplicate", "nullable"):
        index = (
            frame.index.tz_localize("UTC")
            if variant == "utc"
            else pd.Index(np.arange(len(frame)) // 2)
        )

        def adapt(value):
            if not isinstance(value, (pd.Series, pd.DataFrame)) or len(value) != len(frame):
                return value
            value = value.set_axis(index)
            if variant != "nullable":
                return value
            if isinstance(value, pd.Series):
                return value.astype("Float64") if value.dtype == "float64" else value
            return value.astype({k: "Float64" for k in value if value[k].dtype == "float64"})

        if timed and variant != "utc":
            # Row numbers cannot identify a session or an irregular sampling interval.
            with pytest.raises(ValueError, match="DatetimeIndex"):
                func(*map(adapt, plan.args), **{k: adapt(v) for k, v in plan.kwargs.items()})
            index = frame.index.repeat(2)[: len(frame)]
        result = func(*map(adapt, plan.args), **{k: adapt(v) for k, v in plan.kwargs.items()})
        history = result[0] if isinstance(result, tuple) else result
        pd.testing.assert_index_equal(history.index, index)
        if variant == "duplicate":
            reference = history
        if variant == "nullable":
            if isinstance(history, pd.Series):
                pd.testing.assert_series_equal(history, reference, check_exact=True)
            else:
                pd.testing.assert_frame_equal(history, reference, check_exact=True)


def test_duplicate_labels_preserve_window_positions():
    bars = deterministic_ohlcv().iloc[:120]
    repeated = bars.set_axis(bars.index.repeat(2)[: len(bars)])
    for calc in (
        lambda d: ta.thermometer(d.high, d.low),
        lambda d: ta.tos_standard_deviation_all(d, length=31),
        lambda d: ta.ichimoku_cloud(d.high, d.low, d.close)[0],
    ):
        pd.testing.assert_frame_equal(calc(repeated), calc(bars).set_axis(repeated.index))
