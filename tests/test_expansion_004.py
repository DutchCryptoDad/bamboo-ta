"""Public contract and numerical regression tests for Pine Script Expansion 004."""

import inspect
import warnings

import numpy as np
import pandas as pd
import pytest

import bamboo_ta as bta
from bamboo_ta import start_here
from bamboo_ta.testing import SeriesAlignmentError
from tools.expansion_004_reference import CASES, market, reference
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


def test_no_range_and_doji_conventions():
    fixed = pd.Series([50.0] * 100)
    assert bta.moving_average_contrarian_indicator(fixed).isna().all().all()
    assert bta.buy_sell_volume_period(fixed, fixed, fixed, fixed).iloc[-1].eq(0).all()
    assert bta.directional_volume_average(fixed, fixed, fixed).iloc[-1].eq(0).all()


def test_reliability_uses_negative_sign_and_percentage_points():
    close = pd.Series([100.0, 110.0, 104.5])
    result = bta.statistical_reliability_index(
        close, length=2, return_weight=1.0, variation_weight=0.0, bias_weight=0.0
    )
    assert result.sri.iloc[-1] == pytest.approx(0.05)


def test_reliability_interpolates_between_rank_midpoints():
    # Five ordered returns have percentile positions 10, 30, 50, 70 and 90.
    close = pd.Series(100 * np.cumprod([1.0, 1.01, 1.02, 1.03, 1.04, 1.05]))
    for percentile, expected in [(0, 0.01), (25, 0.0175), (90, 0.05), (100, 0.05)]:
        actual = bta.statistical_reliability_index(
            close,
            length=5,
            percentile=percentile,
            return_weight=1.0,
            bias_weight=0.0,
            variation_weight=0.0,
        )
        assert actual.sri.iloc[-1] == pytest.approx(-expected, abs=1e-12)
