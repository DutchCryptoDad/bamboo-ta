"""Public contract and numerical regression tests for Pine Script Expansion 007."""

import inspect
import warnings

import numpy as np
import pandas as pd
import pytest

import bamboo_ta as bta
from bamboo_ta import start_here
from bamboo_ta.testing import SeriesAlignmentError
from tools.expansion_007_reference import CASES, market, reference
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


def test_liquidity_confirmation_and_break_are_separate():
    high = pd.Series([1.0, 2.0, 4.0, 3.0, 2.0, 5.0])
    result = bta.liquidity_pools(high, high - 1, depth=2)
    assert result.lp_high.iloc[:4].isna().all()
    assert result.lp_high.iloc[4] == 4
    assert list(result.lp_buy_side) == [0, 0, 0, 0, 0, 1]


def test_balanced_price_range_delays_the_alert():
    high = pd.Series([12.0, 9.0, 7.0, 9.0, 12.0, 11.0])
    low = pd.Series([10.0, 8.0, 6.0, 8.0, 10.0, 10.0])
    result = bta.balanced_price_range(high, low)
    assert result.bpr_bull.tolist() == [0, 0, 0, 0, 0, 1]
    assert result.bpr_lower.iloc[-1] == 7
    assert result.bpr_upper.iloc[-1] == 10


def test_no_directed_money_flow_is_undefined():
    price = pd.Series([50.0] * 40)
    result = bta.adaptive_money_flow_index(price, price, price, price)
    assert result.amfi_raw.isna().all()
    assert result.amfi_adjusted.isna().all()


def test_daily_btc_reference_values_and_events():
    import json
    from pathlib import Path

    path = Path(bta.__file__).parent / "data" / "BTC_USDT-1d.json"
    frame = pd.DataFrame(json.loads(path.read_text())[:-1], columns=["time", *tv.BARS])
    frame.index = pd.to_datetime(frame.pop("time"), unit="ms", utc=True)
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
