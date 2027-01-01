"""Small independent calculations for the opt-in chart conventions."""

import numpy as np
import pandas as pd
import pytest

import bamboo_ta as bta
from tools.audit_chart_references import pine_divergence, replay_obv


def check(actual, expected):
    np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-9, equal_nan=True)


def test_seeds_and_chart_bands():
    c = pd.Series([10.0, 12.0, 11.0, 16.0, 9.0])
    check(
        bta.average_true_range(c + 1, c - 1, c, length=2, tradingview=True),
        [np.nan, 2.5, 2.25, 4.125, 6.0625],
    )
    check(
        bta.relative_strength_index(c, period=2, tradingview=True),
        [np.nan, np.nan, 200 / 3, 600 / 6.5, 300 / 10.25],
    )
    trend = bta.supertrend(c + 1, c - 1, c, length=2, multiplier=1.0, tradingview=True)
    check(trend.iloc[:, 0], [np.nan, 14.5, 13.25, 11.875, 15.0625])
    check(trend.iloc[:, 1], [np.nan, -1, -1, 1, -1])
    bands = bta.bollinger_bands(c, length=2, stable=True)
    check(bands.bb_upper, [np.nan, 13, 12.5, 18.5, 19.5])
    with pytest.raises(ValueError):
        bta.supertrend(c + 1, c - 1, c, length=2, atr_mamode="ema", tradingview=True)


@pytest.mark.parametrize("variant", ["pine", "double"])
def test_mfi_reference(variant):
    c = pd.Series([2.0, 4.0, 2.0, 4.0, 6.0, 3.0, 1.0, 3.0])
    result = bta.stochastic_momentum_index_mfi(
        c + 2,
        c - 1,
        c,
        c * 0 + 1,
        variant=variant,
        mfi_length=2,
        smi_k_length=2,
        smi_d_length=1,
        signal_length=1,
        dynamic_zone_sample_length=4,
    )
    # First up fraction is one. The next two windows both contain 4 up and 2 down.
    if variant == "pine":
        check(result.iloc[:, 0], [0, 0, -50, 0, 50, -50, -50, 50])
        check(result.iloc[-1, 3:6], [50, -50, -50])
        check(result.iloc[-1, 6:], [40, -40])
    else:
        check(result.iloc[:, 0], [np.nan, np.nan, -100, np.nan, 100, -100, -100, 100])
        check(result.iloc[-1, 3:6], [100, -100, -100])
    check(result.iloc[-1, 1:3], [result.iloc[-1, 0], 0])


@pytest.mark.parametrize(
    "name, options",
    [
        ("relative_strength_index", dict(tradingview=True)),
        ("average_true_range", dict(tradingview=True)),
        ("supertrend", dict(tradingview=True)),
        ("bollinger_bands", dict(stable=True)),
        ("stochastic_momentum_index_mfi", dict(variant="pine")),
        ("stochastic_momentum_index_mfi", dict(variant="double")),
    ],
)
def test_chart_routes_and_causality(name, options):
    c = pd.Series(np.random.default_rng(42).uniform(50, 80, 160))
    df = pd.DataFrame(dict(open=c, high=c + 2, low=c - 1, close=c, volume=c * 3))
    df.index = pd.date_range("2020", periods=len(c), tz="UTC")
    original = df.copy()
    actual = getattr(df.bta, name)(**options)
    shortened = getattr(df.iloc[:110].bta, name)(**options)
    check(actual.iloc[:110], shortened)
    shifted = getattr(df.bta, name)(prefix="tv", offset=1, fillna=-8.0, **options)
    check(shifted, actual.shift(1).fillna(-8.0))
    pipe = bta.IndicatorPipeline(lookahead=False)
    pipe.add(name, **options)
    pipe.run(df, multiprocess=False, show_progress=False)
    check(pipe.get_result(name), actual)
    pd.testing.assert_frame_equal(df, original)
    if name == "relative_strength_index":
        check(actual, bta.relative_strength_index(c, tradingview=True))


def test_doble_macd_confirmation():
    c = pd.Series(np.random.default_rng(42).uniform(50, 80, 600))
    macd = bta.double_macd_x(c + 2, c - 1, c)
    for bearish, price, side in [(True, c + 2, "bearish"), (False, c - 1, "bullish")]:
        events = pine_divergence(macd.macd_2, price, bearish=bearish)
        assert events.event.any()
        check(events.event, macd[f"regular_{side}_div"])


def test_conditioned_obv_only_reads_first_level():
    frame = pd.DataFrame(dict(close=[2, 3, 3, 1], volume=[2, 3, 4, 5], OBV=[1, 99, 99, 99]))
    check(replay_obv(frame, 3), [2, 1, -2])


@pytest.mark.parametrize("variant", ["pine", "double"])
def test_smi_default_windows_with_scalar_ema(variant):
    # Independent signed cash flows, EMA recurrences and sorted order statistics.
    rng = np.random.default_rng(184)
    price = rng.integers(10, 90, 150).tolist()
    volume = rng.integers(1, 200, 150).tolist()
    c = pd.Series(price, dtype="Float64")
    result = bta.stochastic_momentum_index_mfi(c + 5, c - 2, c, pd.Series(volume), variant=variant)
    flows = [0] + [
        np.sign(price[i] - price[i - 1]) * price[i] * volume[i] for i in range(1, len(c))
    ]
    money, values = [], []
    states = {}

    def ema(key, x):
        states[key] = (2 * states.get(key, x) + x) / 3
        return states[key]

    for i in range(len(c)):
        if i >= 12:
            window = flows[i - 12 : i + 1]
            money.append(100 * sum(max(0, v) for v in window) / sum(abs(v) for v in window))
        if variant == "double" and i < 24:
            continue
        top = max(money[-13:], default=0)
        bottom = min(money[-13:], default=0)
        delta = money[-1] - (top + bottom) / 2 if money else 0
        width = top - bottom
        if variant == "double":
            value = 200 * ema("a", ema("b", delta)) / ema("c", ema("d", width))
        else:
            value = ema("a", 100 * delta / width if width else 0)
        signal = ema("signal", value)
        values.append(value)
        check(result.iloc[i, :3], [value, signal, value - signal])
        if len(values) >= 50:
            ordered = sorted(values[-50:])
            check(result.iloc[i, 3:6], [ordered[44], ordered[4], ordered[24]])


def test_missing_wilder_and_flat_mfi():
    c = pd.Series([1.0, 3.0, np.nan, 4.0, 3.0, 3.0], dtype="Float64")
    check(
        bta.relative_strength_index(c, period=2, tradingview=True),
        [np.nan] * 4 + [200 / 3, 200 / 3],
    )
    flat = pd.Series([1.0] * 60, index=[1] * 60)
    values = bta.stochastic_momentum_index_mfi(flat, flat, flat, flat * 0, variant="pine")
    check(values.iloc[:, 0], np.zeros(60))
    assert values.index.equals(flat.index)
    with pytest.raises(ValueError):
        bta.stochastic_momentum_index_mfi(flat, flat, flat, flat, variant="invalid")
