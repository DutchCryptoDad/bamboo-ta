"""Public contract and numerical regression tests for Pine Script Expansion 005."""

import inspect
import warnings

import numpy as np
import pandas as pd
import pytest

import bamboo_ta as bta
from bamboo_ta import start_here
from bamboo_ta.testing import SeriesAlignmentError
from tools.expansion_005_reference import CASES, market, reference
from tools import validate_tradingview as tv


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


def test_strict_fractals_use_confirmation_time_and_reject_ties():
    h = pd.Series([1.0, 2.0, 4.0, 3.0, 1.0])
    result = bta.strict_fractals(h, -h, length=5, lookahead=False)
    assert result.sf_top.tolist() == result.sf_bottom.tolist() == [0, 0, 0, 0, 1]
    h.iloc[1] = 4
    assert not bta.strict_fractals(h, -h, length=5).to_numpy().any()
    with pytest.raises(ValueError):
        bta.strict_fractals(h, -h, length=4)


def test_current_basis_cross_is_distinct_from_moving_line_cross():
    close = pd.Series([1.0, 3.0, 5.0])
    # Previous close 3 is above the previous basis 2 but below today's basis 4.
    assert bta.current_band_crossings(close, length=2).cbc_long.iloc[-1] == 1


def test_volume_threshold_equality_and_ties():
    volume = pd.Series([5.0, 10.0, 10.0, 21.0])
    assert bta.volume_flag(volume).vflag_spike.tolist() == [0, 0, 0, 1]
    assert bta.rolling_volume_peak(volume, length=2).rvp_at_peak.tolist() == [0, 1, 1, 1]


def test_engulfing_raw_marker_and_filtered_entry_are_separate():
    opening = pd.Series([1.0, 5.0, 4.0])
    close = pd.Series([2.0, 4.0, 7.0])
    result = bta.extreme_engulfing(opening, close)
    assert result.eeng_bull.iloc[-1] == 1
    assert result.eeng_long.iloc[-1] == 0


def test_equal_distance_on_linear_ramp_does_not_contract():
    close = pd.Series(np.arange(100) * 0.6 + 100)
    assert not bta.urika_relative_price(close).urp_contracting.any()


def test_full_window_extrema_do_not_signal_early():
    price = pd.Series(np.arange(1.0, 22.0))
    peak = bta.rolling_volume_peak(price)
    assert peak.rvp_peak.first_valid_index() == 13
    assert not peak.rvp_at_peak.iloc[:13].any()
    bands = bta.range_return_signals(price + 1, price - 1, price)
    assert bands.rrs_mid.first_valid_index() == 19
    assert not bands.iloc[:20, 3:].to_numpy().any()
