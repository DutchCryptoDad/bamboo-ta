"""Public contract and numerical regression tests for Pine Script Expansion 003."""
import inspect
import warnings

import numpy as np
import pandas as pd
import pytest

import bamboo_ta as bta
from bamboo_ta import start_here
from bamboo_ta.testing import SeriesAlignmentError
from tools.expansion_003_reference import CASES, reference
from tools.expansion_003_reference import market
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
        bad = "invalid" if isinstance(value, (bool, str)) else (float("nan") if isinstance(value, float) else -1)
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
                assert result[signal].notna().all()


def test_delayed_pivot_and_equality():
    prices = pd.Series([1., 3., 1., 2., 2., 1.])
    result = bta.higher_order_pivots(prices, -prices)
    assert result.hop_high1.tolist() == [0, 0, 0, 1, 0, 0]
    fraction = bta.impulse_base(prices*0, prices*2, prices*0, prices)
    assert not fraction[["is_base", "is_impulse"]].any().any()


def test_both_breakout_limits_hit():
    from bamboo_ta._pine_series import follow

    values = follow([10, 14], [10, 8], [10, 11], [1, 1], [1, 0], [0, 0], 1.5, 1, 5)
    assert values[:4].tolist() == [[1, 0], [0, 0], [0, 1], [0, 0]]


def test_native_study_scope():
    from tools.validate_expansion_003 import studies

    packs = studies()
    assert len(packs) == 6
    settings = [s for pack in packs.values() for s in pack["cases"]]
    assert len(settings) == 102
    assert {s["id"] for s in settings if not s["params"]} == set(CASES)
    assert all(s["new_indicator"] and s["decimals"] == 12 for s in settings)


def test_delayed_events_on_bitcoin_history():
    from tools.validate_pine import datasets

    bars = datasets()["btc"]
    for name in ("higher_order_pivots", "breakout_follow_through", "icc_market_structure"):
        expected = reference(bars, name)
        actual = tv.calculate(name, bars, {})
        pd.testing.assert_frame_equal(actual, expected, check_dtype=False, check_exact=True)


def test_study_roundtrip_does_not_certify_native_parity(tmp_path):
    """Test CSV transport using fixture values only. Never count them as V4."""
    from tools.validate_expansion_003 import read_batch, studies

    packs = studies()
    bars = market().iloc[:40]
    for key, pack in packs.items():
        prefix = pack["context"]["prefix"]
        columns = {prefix + output: 0. for case in pack["cases"] for output in case["outputs"].values()}
        columns.update({prefix + "bta_volume": bars.volume, prefix + "bta_bar": range(len(bars)),
                        prefix + "bta_precision": 1.234567891234})
        frame = bars.drop(columns="volume").join(pd.DataFrame(columns, index=bars.index))
        path = tmp_path / (key + ".csv")
        frame.to_csv(path, index_label="time")
        _, data = read_batch(path, packs, "1D")
        assert list(data) == [key]
        assert len(data[key]) == len(bars) - 1
        assert data[key].attrs["export_decimals"] == 12
        frame.iloc[1:].to_csv(path, index_label="time")
        with pytest.raises(ValueError, match="Incomplete history"):
            read_batch(path, packs, "1D")
