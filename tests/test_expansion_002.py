"""Public contract and numerical regression tests for Pine Script Expansion 002."""
import inspect
import warnings

import numpy as np
import pandas as pd
import pytest

import bamboo_ta as bta
from bamboo_ta import start_here
from bamboo_ta.testing import SeriesAlignmentError
from tools.expansion_002_reference import CASES, reference
from tools.validate_expansion_002 import engine, market
from tools import validate_tradingview as tv


def arguments(name, data):
    return [data[key.rstrip("_")] for key, p in inspect.signature(getattr(bta, name)).parameters.items()
            if p.default is inspect.Parameter.empty]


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
        metric = tv.compare(expected[column], actual[column], new_indicator=True,
                            profile="mathematical", exact=column in case["signals"], decimals=15)
        assert metric["status"] == "MATCH", (column, metric)
    for stop in (55, 215, 799):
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
    pd.testing.assert_frame_equal(method(prefix="q", offset=1, fillna=-8),
                                  direct.shift(1).fillna(-8).add_prefix("q_"))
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
        bad = "yes" if isinstance(value, bool) else -1
        with pytest.raises(ValueError):
            method(**{key: bad})


@pytest.mark.parametrize("name", CASES)
def test_short_flat_and_zero_ranges(name):
    fn = getattr(bta, name)
    for n in (1, 200):
        for value in (0., 5.):
            data = market().iloc[:n] * 0 + value
            with warnings.catch_warnings():
                warnings.simplefilter("error", RuntimeWarning)
                result = fn(*arguments(name, data))
            assert result.index.equals(data.index)
            assert not np.isinf(result.to_numpy()).any()
            for signal in CASES[name]["signals"]:
                assert set(result[signal].unique()) <= {-1, 0, 1}


def test_pivots_emit_at_confirmation_and_use_rightmost_tie():
    high = pd.Series([1., 2., 4., 4., 3., 1., 2.])
    out = bta.swing_percentile_lines(high, -high, strength=2)
    assert out.iloc[:5].isna().all().all()
    assert out.iloc[5].tolist() == [4., -4., -2., 0., 2.]
    pd.testing.assert_series_equal(out.iloc[5], out.iloc[6], check_names=False)


def test_gap_boundary_and_raw_price_direction():
    x = pd.Series([10., 11., 9., 10., 10.])
    result = bta.gap_size(x, x*0+10, threshold=1., percent=False)
    assert result.gap_trigger.tolist() == [0, 1, 1, 0, 0]
    assert result.gap_up.tolist() == [0, 1, 0, 0, 0]
    assert result.gap_down.tolist() == [0, 0, 1, 0, 0]
    assert bta.gap_size(x, x*0+10).gap_value.iloc[1] == pytest.approx(100/11)


def test_prior_estimate_ignores_current_close():
    data = market().iloc[:10]
    a = data.bta.alpha_sutte()
    data.loc[data.index[-1], "close"] += 0.1
    b = data.bta.alpha_sutte()
    assert a.sutte_estimate.first_valid_index() == data.index[4]
    pd.testing.assert_series_equal(a.sutte_estimate, b.sutte_estimate)


def test_volume_rank_thresholds_and_midpoint():
    volume = pd.Series([1., 2., 3., 4., 4., 5., 5.])
    c = pd.Series([1., 1., 1., 1., 1.5, 0.5, 1.])
    result = bta.volume_spread_signals(c*0+2, c*0, c, volume, length=4)
    assert result.vsa_up.iloc[4] and result.vsa_down.iloc[5]
    assert result.iloc[6].sum() == 0


@pytest.mark.skipif(not (tv.ROOT/".pine-env/python/bin/python").is_file(), reason="Optional PyneCore")
def test_independent_engine():
    data = market()
    expected = engine(data, tv.ROOT/".pine-env/python/bin/python")
    for name, case in CASES.items():
        for suffix, params in (("", {}), ("_alt", case["alternate"])):
            actual = tv.calculate(name, data, params)
            for k in case["outputs"]:
                result = tv.compare(expected[k+suffix], actual[k], profile="external",
                                    new_indicator=True, decimals=12, exact=k in case["signals"])
                assert result["status"] == "MATCH", (name, k, result)


def test_pine_ema_seed_and_missing_observations():
    from bamboo_ta._pine_stats import ema

    source = pd.Series([np.nan, 3., 9., np.nan, 6., 12., np.nan, 1.])
    expected = pd.Series([np.nan]*4 + [6., 9., np.nan, 5.])
    pd.testing.assert_series_equal(ema(source, 3), expected)
    assert ema(source.iloc[:4], 3).isna().all()


def test_lag_filter_starts_after_seed_then_growth():
    close = pd.Series([2., 8., 5., 7., 8.])
    result = bta.time_series_lag_reduction_filter(close, length=3, reduction=2.)
    np.testing.assert_allclose(result.lag_ema, [np.nan, np.nan, 5., 6., 7.])
    np.testing.assert_allclose(result.lag_filtered, [np.nan]*3 + [6*(6/5)**2, 7*(7/6)**2])


def test_pine_smoothed_outputs_use_full_initial_mean():
    close = pd.Series([10., 11., 14., 18., 23., 29., 36., 44.])
    high, low = close + 2, close - 2
    proxy = bta.larry_williams_proxy_index(close + pd.Series([0., 0., 2.] + [0.]*5),
                                          high, low, close, length=3)
    assert proxy.lwpi.first_valid_index() == 2
    assert proxy.lwpi.iloc[2] == pytest.approx(50 + 50 * 2/13)
    congestion = bta.katsanos_congestion_index(high, low, close, length=3, smooth=2)
    assert congestion.congestion.first_valid_index() == 3
    dahl = bta.dahl_oscillator(close, length=2, lag=1, smooth=3)
    assert dahl.dahl.first_valid_index() == 5
    assert dahl.dahl.iloc[5] == pytest.approx(100.)


def test_gap_size_native_one_percent_boundary():
    # The DOGEBTC daily export reports 0.9999999999999898 with a true up flag.
    opens = pd.Series([1e-6] * 6)
    closes = pd.Series([0.00000099, 0.00000101, 0.000000990001, 0.000001009999, 1e-6, 1e-6])
    result = bta.gap_size(opens, closes)
    assert result.gap_value.iloc[1] == 100 * (1 - closes.iloc[0] / opens.iloc[1]) < 1
    assert result.gap_trigger.tolist() == [0, 1, 1, 0, 0, 0]
    assert result.gap_up.tolist() == [0, 1, 0, 0, 0, 0]
    assert result.gap_down.tolist() == [0, 0, 1, 0, 0, 0]
    assert bta.gap_size(opens, closes, threshold=1.000000002).gap_trigger.sum() == 0
