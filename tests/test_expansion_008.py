"""Public contract and numerical regression tests for Pine Script Expansion 008."""

import inspect
import warnings

import numpy as np
import pandas as pd
import pytest

import bamboo_ta as bta
from bamboo_ta import start_here
from bamboo_ta.testing import SeriesAlignmentError
from tools import validate_tradingview as tv
from tools.expansion_008_reference import CASES, market, reference


def arguments(name, data):
    return [
        data[key.rstrip("_")]
        for key, p in inspect.signature(getattr(bta, name)).parameters.items()
        if p.default is inspect.Parameter.empty
    ]


@pytest.mark.parametrize("name", CASES)
@pytest.mark.parametrize("alternate", (False, True))
def test_reference_and_causality(name, alternate):
    case = CASES[name]
    params = case["alternate"] if alternate else {}
    bars = market()
    expected = reference(bars, name, alternate)
    actual = tv.calculate(name, bars, params)
    assert list(actual) == case["outputs"]
    for column in actual:
        metric = tv.compare(
            expected[column],
            actual[column],
            new_indicator=True,
            profile="mathematical",
            exact=column in case["signals"],
            decimals=15,
        )
        assert metric["status"] == "MATCH", (column, metric)
    for stop in (55, 215, 1299):
        changed = bars.copy()
        changed.iloc[stop:] *= 3
        for data in [bars.iloc[:stop], changed]:
            result = tv.calculate(name, data, params)
            pd.testing.assert_frame_equal(actual.iloc[:stop], result.iloc[:stop], check_exact=True)


@pytest.mark.parametrize("name", CASES)
def test_interfaces(name):
    case = CASES[name]
    fn = getattr(bta, name)
    assert start_here._resolve_indicator(case["category"], name) is fn
    doc = start_here._load_indicator_doc(case["category"], name)
    for section in ("Formula:", "Parameters:", "Returns:", "Examples:", "Sources:"):
        assert section in doc
    params = inspect.signature(fn).parameters
    assert {k: params[k].default for k in case["defaults"]} == case["defaults"]
    data = market().iloc[:240].astype("Float64")
    data.index = data.index[:120].repeat(2)
    data.iloc[100, :] = pd.NA
    before = data.copy()
    inputs = arguments(name, data)
    assert fn(*(x[:0] for x in inputs)) is None
    if len(inputs) > 1:
        with pytest.raises(SeriesAlignmentError):
            fn(inputs[0][::-1], *inputs[1:])
    direct = fn(*inputs)
    assert direct.index.equals(data.index)
    assert not np.isinf(direct.to_numpy()).any()
    method = getattr(data.bta, name)
    pd.testing.assert_frame_equal(
        method(prefix="q", offset=1, fillna=-8), direct.shift(1).fillna(-8).add_prefix("q_")
    )
    pipe = bta.IndicatorPipeline(lookahead=False)
    pipe.add(name, prefix="one").add(name, prefix="two", **case["alternate"])
    joined = pipe.run(data.copy(), show_progress=False)
    for label, kwargs in (("one", {}), ("two", case["alternate"])):
        expected = method(prefix=label, **kwargs)
        pd.testing.assert_frame_equal(joined[expected.columns], expected)
    pd.testing.assert_frame_equal(data, before)
    with pytest.raises(ValueError):
        method(offset=-1, lookahead=False)
    for key, value in case["defaults"].items():
        bad = (
            "invalid"
            if isinstance(value, (bool, str))
            else (float("nan") if isinstance(value, float) else -1)
        )
        with pytest.raises(ValueError):
            method(**{key: bad})


@pytest.mark.parametrize("name", CASES)
def test_short_flat_and_zero_ranges(name):
    fn = getattr(bta, name)
    for n in (1, 200):
        for value in (0.0, 5.0):
            data = market().iloc[:n] * 0 + value
            with warnings.catch_warnings():
                warnings.simplefilter("error", RuntimeWarning)
                result = fn(*arguments(name, data))
            assert result.index.equals(data.index)
            assert not np.isinf(result.to_numpy()).any()
            for signal in CASES[name]["signals"]:
                assert result[signal].notna().all()


def test_daily_btc_reference_values_and_events():
    import json
    from pathlib import Path

    path = Path(bta.__file__).parent / "data" / "BTC_USDT-1d.json"
    frame = pd.DataFrame(json.loads(path.read_text())[:-1], columns=["time", *tv.BARS])
    frame.index = pd.to_datetime(frame.pop("time"), unit="ms", utc=True)

    # Equal flow must stay neutral, even when separate rolling means differ by an ulp.
    faith = frame.bta.faith_indicator()
    weight = 200 * frame.volume / frame.volume.rolling(30, min_periods=1).max()
    active = frame.volume.diff() > 0
    buyers = weight.where((frame.high.diff() > 0) & active, 0.0)
    sellers = weight.where((frame.low.diff() < 0) & active, 0.0)
    for end in (1276, 1460):
        window = slice(end - 9, end + 1)
        assert sum(buyers.iloc[window]) == sum(sellers.iloc[window])
        assert faith.faith_score.iloc[end] == 0
    assert frame.bta.predictive_weighted_average().pwa_exit_signal.iloc[0] == 0

    for name, case in CASES.items():
        for alternate in (False, True):
            params = case["alternate"] if alternate else {}
            actual = tv.calculate(name, frame, params)
            expected = reference(frame, name, alternate)
            pd.testing.assert_index_equal(actual.index, expected.index)
            for column in case["outputs"]:
                metric = tv.compare(
                    expected[column],
                    actual[column],
                    exact=column in case["signals"],
                    profile="mathematical",
                    new_indicator=True,
                    decimals=12,
                )
                # Sparse signals may be absent on BTC. The synthetic tests require transitions.
                assert not metric["differences"] and not metric["nan_differences"], (
                    name,
                    column,
                    params,
                    metric,
                )


def test_midpoint_quartiles_and_single_observation():
    prices = pd.Series([10.0, 20.0, 30.0, 40.0])
    result = bta.rolling_quartiles(prices, length=4)
    assert result.iloc[:3].isna().all().all()
    assert result.iloc[-1].tolist() == [15.0, 25.0, 35.0, 20.0]
    assert bta.rolling_quartiles(prices, length=1).iloc[-1].tolist() == [40.0, 40.0, 40.0, 0.0]


def test_flat_rsi_window_does_not_invent_a_trend_switch():
    data = market()
    switches = bta.trend_shift_events(data.close, data.volume)
    for position in (606, 609, 760, 806, 809):
        assert not switches.iloc[position].any()


def test_linked_profiles_share_confirmation_and_expose_distinct_features():
    bars = market()
    hits = bars.bta.liquidity_sweeps()
    targets = bars.bta.liquidity_rejection_targets()
    np.testing.assert_array_equal(hits.sweep_bull, targets.lrt_buy)
    np.testing.assert_array_equal(hits.sweep_bear, targets.lrt_sell)
    np.testing.assert_allclose(targets.lrt_long_target, bars.close + 2 * (bars.close - bars.low))
    raw = bars.bta.candle_spread_oscillator(length=50)
    bands = bars.bta.hull_candle_strength()
    np.testing.assert_allclose(raw.cso_value * 100, bands.hcs_value, atol=1e-9, rtol=0)
    assert not raw.cso_bull.equals(bands.hcs_bull)


def test_reference_windows_and_seeds():
    bars = market()
    result = bars.bta.rolling_sharpe_oscillator(length=20, smoothing=5)
    assert result.rso_value.iloc[:24].isna().all()
    assert result.rso_value.iloc[24] == pytest.approx(result.rso_annualized.iloc[20:25].mean())
    assert bars.bta.market_forecast_cluster().mfc_momentum.iloc[:3].isna().all()
