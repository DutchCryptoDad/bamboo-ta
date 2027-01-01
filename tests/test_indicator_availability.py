"""Bar availability, measured independently of the frozen calculation corpus."""

import numpy as np
import pandas as pd
import pytest

import bamboo_ta as bta


@pytest.fixture
def bars():
    rng = np.random.default_rng(42)
    close = pd.Series(
        100 + rng.normal(size=430).cumsum(),
        index=pd.date_range("2024-01-05", periods=430, freq="5min", tz="UTC", name="date"),
    )
    return pd.DataFrame(
        dict(open=close - 0.1, high=close + 1, low=close - 1, close=close, volume=100.0)
    )


def assert_causal(bars, calculate, cut=310):
    """Compare a prefix to both a longer run and one with a different future."""
    expected = calculate(bars.iloc[:cut])
    changed = bars.copy()
    changed.iloc[cut:] += 1000
    for data in (bars, changed):
        actual = calculate(data).iloc[:cut]
        check = (
            pd.testing.assert_series_equal
            if isinstance(actual, pd.Series)
            else pd.testing.assert_frame_equal
        )
        check(actual, expected, rtol=0, atol=1e-9)


@pytest.mark.parametrize("length", [15, 20])
def test_dpo_availability(bars, length):
    dpo = bta.detrended_price_oscillator
    lag = length // 2 + 1
    close = bars.close
    ma = close.rolling(length).mean()
    centered = dpo(close, length)
    np.testing.assert_allclose(centered, close - ma.shift(-lag), rtol=0, atol=1e-9)
    assert centered.tail(lag).isna().all()
    np.testing.assert_allclose(
        dpo(close, length, centered=False), close - ma.shift(lag), rtol=0, atol=1e-9
    )
    assert_causal(bars, lambda f: dpo(f.close, length, centered=False))
    assert_causal(bars, lambda f: dpo(f.close, length, offset=lag))


def cloud(frame, **options):
    return bta.ichimoku_cloud(frame.high, frame.low, frame.close, **options)


@pytest.mark.parametrize("freq", ["5min", "1h", "1D", "B"])
@pytest.mark.parametrize("kijun", [1, 12, 26])
def test_cloud_projection_matches_later_history(bars, freq, kijun):
    bars.index = pd.date_range(
        end="2024-01-05 12:00", periods=len(bars), freq=freq, tz="UTC", name="date"
    )
    history, future = cloud(bars, kijun=kijun)
    lag = kijun - 1
    np.testing.assert_array_equal(history[f"ICS_{kijun}"], bars.close.shift(-lag))
    assert future.index.equals(pd.date_range(bars.index[-1], periods=kijun, freq=freq)[1:])
    assert future.index.name == "date"
    assert future.notna().all().all()
    _, early = cloud(bars.iloc[:310], kijun=kijun)
    pd.testing.assert_frame_equal(early, history.iloc[310 : 310 + lag, :2], check_freq=False)
    assert_causal(bars, lambda f: cloud(f, kijun=kijun, include_chikou=False)[0])


def test_cloud_spacing_and_fill(bars):
    missing = bars.drop(bars.index[10])
    with pytest.raises(ValueError, match="freq"):
        cloud(missing)
    _, projection = cloud(missing, freq="5min")
    assert projection.index[0] == bars.index[-1] + pd.Timedelta(minutes=5)
    bars.index = pd.RangeIndex(11, 871, 2)
    raw, future = cloud(bars)
    assert list(future.index) == list(range(871, 921, 2))
    filled, _ = cloud(bars, fillna="ffill")
    pd.testing.assert_frame_equal(filled, raw.ffill())
    pd.testing.assert_frame_equal(cloud(bars, fillna=True)[0], raw.fillna(0.0))
    pd.testing.assert_frame_equal(cloud(bars, fillna=False)[0], raw)
    shifted, projected = cloud(bars, offset=2)
    combined = pd.concat([raw.iloc[:, :2], future]).shift(2)
    pd.testing.assert_frame_equal(pd.concat([shifted.iloc[:, :2], projected]), combined)


@pytest.mark.parametrize("length", [None, 31])
def test_tos_fit_only_known_at_endpoint(bars, length):
    def fit(f):
        return bta.tos_standard_deviation_all(f, length=length, stds=[1])

    for end in (160, 310):
        frame = bars.iloc[:end]
        sample = frame.close if length is None else frame.close.tail(length)
        x = np.arange(len(sample)) - (len(sample) - 1) / 2
        endpoint = sample.mean() + x[-1] * (x @ sample) / (x @ x)
        expected = endpoint + np.array([0, -1, 1]) * sample.std()
        np.testing.assert_allclose(fit(frame).iloc[-1], expected, atol=1e-9, rtol=0)
        assert not np.isclose(fit(bars).iloc[end - 1, 0], endpoint)


def macd(f, **kw):
    return bta.double_macd_x(f.high, f.low, f.close, **kw)


@pytest.mark.parametrize("width", [5, 11])
def test_macd_fractals_and_divergences(bars, width):
    opts = dict(fractal_bars=width, show_hidden_bullish_div=True, show_hidden_bearish_div=True)
    actual = macd(bars, **opts)
    radius = width // 2
    for side, sign, price, direction in [
        ("top", 1, bars.high, "bearish"),
        ("bot", -1, bars.low, "bullish"),
    ]:
        extrema = pd.Series(np.nan, index=bars.index)
        regular = pd.Series(False, index=bars.index)
        hidden = regular.copy()
        prev = None
        values = sign * actual.macd_2
        for end in range(width - 1, len(bars)):
            window = values.iloc[end + 1 - width : end + 1]
            center = end - radius
            if values.iloc[center] != window.max() or (window == window.max()).sum() != 1:
                continue
            extrema.iloc[end] = actual.macd_2.iloc[center]
            if prev is not None:
                dp = sign * (price.iloc[center] - price.iloc[prev])
                dm = values.iloc[center] - values.iloc[prev]
                regular.iloc[end] = dp > 0 and dm < 0
                hidden.iloc[end] = dp < 0 and dm > 0
            prev = center
        np.testing.assert_array_equal(actual[f"fractal_{side}"], extrema)
        for kind, expected in [("regular", regular), ("hidden", hidden)]:
            assert expected.any()
            np.testing.assert_array_equal(actual[f"{kind}_{direction}_div"], expected)
        last = extrema.last_valid_index()
        assert_causal(bars, lambda f: macd(f, **opts), bars.index.get_loc(last) + 1)
    hidden = macd(bars, show_atlas_zone=False, show_div_labels=False, show_chop_zone=False)
    pd.testing.assert_frame_equal(hidden, macd(bars))
    pd.testing.assert_frame_equal(
        actual[["buy_signal", "sell_signal"]], hidden[["buy_signal", "sell_signal"]]
    )
    with pytest.raises(ValueError, match="odd"):
        macd(bars, fractal_bars=4)


def vidya(f, left, right):
    return bta.volumatic_variable_index_dynamic_average(
        f.open, f.high, f.low, f.close, f.volume, pivot_left_bars=left, pivot_right_bars=right
    )


@pytest.mark.parametrize("left,right", [(3, 3), (2, 4), (3, 0), (0, 2)])
def test_vidya_pine_pivots(bars, left, right):
    bars.iloc[120:123] = bars.iloc[120].to_numpy()
    bars.iloc[175, bars.columns.get_loc("low")] -= 100
    pivots = ["pivot_high", "pivot_low"]
    result = vidya(bars, left, right)
    for name, source in zip(pivots, (bars.high, -bars.close)):
        expected = np.zeros(len(source), dtype=int)
        for i in range(left, len(source) - right):
            sample = source.iloc[i - left : i + right + 1].to_numpy()
            expected[i] = np.argmax(sample[::-1]) == right
        np.testing.assert_array_equal(result[name], expected)

    def confirmed(f):
        df = vidya(f, left, right)
        df[pivots] = df[pivots].shift(right, fill_value=0)
        return df

    assert_causal(bars, confirmed)


def test_harmonic_origin_and_projection(bars):
    def forecast(f):
        return bta.adaptive_harmonic_forecast(
            f.close, fit_lookback=80, extrapolation_bars=7, num_sines=2, return_forecast=True
        )

    for end in (200, 310):
        history, future = forecast(bars.iloc[:end])
        assert future.index.equals(bars.index[end : end + 7])
        assert history.iloc[:-1, 2:].isna().all().all()
        assert history.iloc[:, :2].notna().sum().tolist() == [80, 80]
        assert history.iloc[-1, 2] == pytest.approx(history.iloc[-1, 1] - history.iloc[-2, 1])
        for i in range(3):
            np.testing.assert_array_equal(
                history.iloc[-1, 3 + 7 * i : 10 + 7 * i], future.iloc[:, i]
            )
        trailing, projection = forecast(bars.iloc[end - 80 : end])
        pd.testing.assert_frame_equal(projection, future)
        pd.testing.assert_series_equal(trailing.iloc[-1], history.iloc[-1])
        assert not np.isclose(forecast(bars.iloc[: end + 1])[0].iloc[-2, 0], history.iloc[-1, 0])


def test_adjusted_rsi_with_gaps_and_extremes(bars):
    rsi = bta.relative_strength_index
    close = pd.Series([10.0, 12.0, 11.0, 14.0, np.nan, 17.0, 16.0, 21.0])
    expected = []
    for end in range(len(close)):
        changes = close.diff().iloc[: end + 1].dropna()
        weights = (2 / 3) ** (end - changes.index.to_numpy())
        expected.append(
            np.nan
            if len(changes) < 3
            else 100 * (weights @ changes.clip(lower=0)) / (weights @ changes.abs())
        )
    np.testing.assert_allclose(rsi(close, period=3), expected, rtol=0, atol=1e-9)
    assert rsi(pd.Series(np.ones(40))).isna().all()
    for sign, value in [(1, 100), (-1, 0)]:
        result = rsi(pd.Series(sign * np.arange(40)))
        assert result.first_valid_index() == 14
        assert (result.iloc[14:] == value).all()
    assert_causal(bars, lambda f: rsi(f.close))


@pytest.mark.parametrize("repaint", [True, False])
def test_nadaraya_constant_and_prefix(bars, repaint):
    def smooth(close):
        return bta.nadaraya_watson_smoothers(close, lookback=30, repaint=repaint)

    flat = smooth(pd.Series(np.full(110, 117.3)))
    np.testing.assert_allclose(flat.nwe.iloc[29:], 117.3, rtol=0, atol=1e-9)
    assert not flat.nwe_trend.fillna(0).any()
    assert not flat.nwe_reversal.any()
    assert_causal(bars, lambda f: smooth(f.close))


def test_recursive_rma_uses_first_sample_and_hides_warmup(bars):
    prices = pd.Series([10.0, 13.0, 7.0, 16.0, 22.0])
    expected = [10.0]
    for price in prices.iloc[1:]:
        expected.append(expected[-1] + (price - expected[-1]) / 3)
    expected[:2] = [np.nan, np.nan]
    np.testing.assert_allclose(
        bta.wilders_moving_average(prices, length=3), expected, rtol=0, atol=1e-9
    )
    assert_causal(bars, lambda f: bta.wilders_moving_average(f.close, length=3))


def test_nadaraya_fixed_divisor_waits_for_two_windows():
    close = pd.Series(np.arange(20, dtype=float))
    result = bta.nadaraya_watson_smoothers(close, lookback=5, repaint=False)
    assert result.nwe_trend.iloc[:5].isna().all()
    assert result.nwe_trend.iloc[5:].eq(1).all()
    with pytest.raises(ValueError, match="bandwidth"):
        bta.nadaraya_watson_smoothers(close, lookback=5, bandwidth=0)


def test_cloud_midpoints_and_join(bars):
    history, future = cloud(bars, include_chikou=False)
    joined = bars.join(history)
    assert joined.index.equals(bars.index)
    assert future.index.intersection(bars.index).empty
    assert "ICS_26" not in joined

    def midpoint(end, length):
        window = bars.iloc[end - length : end]
        return (max(window.high) + min(window.low)) / 2

    for end in (160, 310):
        expected = [
            (midpoint(end - 25, 9) + midpoint(end - 25, 26)) / 2,
            midpoint(end - 25, 52),
            midpoint(end, 9),
            midpoint(end, 26),
        ]
        np.testing.assert_allclose(history.iloc[end - 1], expected, atol=1e-9, rtol=0)


def test_projection_infers_cadence_after_loading_timestamps(bars):
    bars.index = pd.DatetimeIndex(list(bars.index))
    assert bars.index.freq is None
    _, spans = cloud(bars.iloc[:310])
    _, forecasts = bta.adaptive_harmonic_forecast(
        bars.close.iloc[:310], extrapolation_bars=7, return_forecast=True
    )
    assert spans.index.equals(bars.index[310:335])
    assert forecasts.index.equals(bars.index[310:317])
