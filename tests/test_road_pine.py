"""Numerical, chronological and application checks for Pine Expansion 009."""

import inspect
import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import bamboo_ta as bta
from bamboo_ta import start_here
from bamboo_ta.testing import SeriesAlignmentError
from tools import validate_tradingview as tv
from tools.road_pine_reference import CASES, market, reference


@pytest.fixture(scope="module")
def candles():
    return market()


@pytest.fixture(scope="module")
def daily():
    path = Path(bta.__file__).parent / "data" / "BTC_USDT-1d.json"
    frame = pd.DataFrame(json.loads(path.read_text())[:-1], columns=["time", *tv.BARS])
    frame.index = pd.to_datetime(frame.pop("time"), unit="ms", utc=True)
    return frame


def arguments(name, data):
    return [
        data[key.rstrip("_")]
        for key, value in inspect.signature(getattr(bta, name)).parameters.items()
        if value.default is inspect.Parameter.empty
    ]


def check_values(name, bars, alternate, *, require_event):
    case = CASES[name]
    params = case["alternate"] if alternate else {}
    result = tv.calculate(name, bars, params)
    expected = reference(bars, name, alternate)
    assert list(result) == case["outputs"]
    for column in result:
        metric = tv.compare(
            expected[column],
            result[column],
            new_indicator=True,
            profile="mathematical",
            exact=column in case["signals"],
            decimals=15,
        )
        assert not metric["differences"] and metric["compared"] > 0, (name, column, metric)
        if require_event:
            assert metric["status"] == "MATCH", (name, column, metric)
    return result


@pytest.mark.parametrize("name", CASES)
@pytest.mark.parametrize("alternate", [False, True])
def test_formula_and_closed_history(name, alternate, candles, daily):
    case = CASES[name]
    full = check_values(name, candles, alternate, require_event=True)
    check_values(name, daily, alternate, require_event=False)
    params = case["alternate"] if alternate else {}
    for cut in (37, 220, 1012, 1299):
        changed = candles.copy()
        changed.iloc[cut:] *= 2.7
        for trial in (changed, candles.iloc[:cut]):
            replay = tv.calculate(name, trial, params)
            pd.testing.assert_frame_equal(replay.iloc[:cut], full.iloc[:cut], check_exact=True)


@pytest.mark.parametrize("name", CASES)
def test_interfaces(name, candles):
    case = CASES[name]
    fn = getattr(bta, name)
    assert start_here._resolve_indicator(case["category"], name) is fn
    assert "Formula:" in start_here._load_indicator_doc(case["category"], name)
    sig = inspect.signature(fn)
    assert {k: sig.parameters[k].default for k in case["defaults"]} == case["defaults"]
    data = candles.iloc[:240].astype("Float64")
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
    for label, kwargs in [("one", {}), ("two", case["alternate"])]:
        expected = method(prefix=label, **kwargs)
        pd.testing.assert_frame_equal(joined[expected.columns], expected)
    pd.testing.assert_frame_equal(data, before)
    with pytest.raises(ValueError):
        method(offset=-1, lookahead=False)
    for key, value in case["defaults"].items():
        with pytest.raises(ValueError):
            method(**{key: np.nan if isinstance(value, float) else -1})


@pytest.mark.parametrize("name", CASES)
def test_flat_and_short_prices(name, candles):
    fn = getattr(bta, name)
    with warnings.catch_warnings():
        warnings.simplefilter("error", RuntimeWarning)
        for count in (1, 240):
            for value in (0.0, 5.0):
                flat = candles.iloc[:count] * 0 + value
                result = fn(*arguments(name, flat))
                assert result.index.equals(flat.index)
                assert not np.isinf(result.to_numpy()).any()
                assert result[CASES[name]["signals"]].notna().all().all()


def test_three_and_four_bar_play_confirmation(candles):
    result = candles.bta.three_four_bar_plays()
    for pos, key in [
        (1012, "bull_three"),
        (1072, "bear_three"),
        (1133, "bull_four"),
        (1193, "bear_four"),
    ]:
        assert result["three_four_bar_plays_" + key].iloc[pos - 1 : pos + 1].tolist() == [0, 1]


def test_tma_variance_starts_on_first_residual(candles):
    data = candles.iloc[:43]
    result = data.bta.tma_residual_bands()
    assert result.iloc[:-1].isna().all().all()
    assert result.iloc[-1].notna().all()
    price = (data.high + data.low + data.close) / 3
    expected = price.rolling(22).mean().rolling(22).mean().iloc[-1]
    assert result.iloc[-1, 1] == pytest.approx(expected + abs(price.iloc[-1] - expected))


def test_flat_position_has_no_size():
    result = bta.close_floor_position_size(pd.Series([100.0, 110.0, 100.0]))
    assert result.iloc[:, 1].isna().tolist() == [True, False, True]
    assert result.iloc[1, 1] == 20
