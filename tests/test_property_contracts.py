from __future__ import annotations

import inspect

from hypothesis import given, strategies as st
import numpy as np
import pandas as pd
import pytest

import bamboo_ta as bta
from bamboo_ta.strategy import IndicatorPipeline
from bamboo_ta.testing import SeriesAlignmentError, public_indicators, validate_indicator_result
from tools.indicator_baselines import (
    build_call_plan,
    compare_result,
    deterministic_ohlcv,
    encode_result,
    load_baselines,
)
from tests.property_metadata import DOMAIN_ASSUMPTIONS, REPRESENTATIVE_PROPERTIES


PRICE_SCALES = st.sampled_from((0.25, 1.0, 17.5))
VOLUME_SCALES = st.sampled_from((0.1, 1.0, 25.0))
INDICATORS = public_indicators()
_, BASELINE_MANIFEST = load_baselines()


def _market_variant(price_scale: float, volume_scale: float, timezone: bool) -> pd.DataFrame:
    frame = deterministic_ohlcv()
    frame.loc[:, ["open", "high", "low", "close"]] *= price_scale
    frame.loc[:, "volume"] *= volume_scale
    if timezone:
        frame.index = frame.index.tz_localize("UTC")
    return frame


@pytest.mark.parametrize("name", tuple(INDICATORS))
@given(price_scale=PRICE_SCALES, volume_scale=VOLUME_SCALES, timezone=st.booleans())
def test_public_indicator_preserves_contract_and_interface_equivalence(
    name: str,
    price_scale: float,
    volume_scale: float,
    timezone: bool,
) -> None:
    """Give every public indicator its own generated valid-OHLCV property."""
    frame = _market_variant(price_scale, volume_scale, timezone)
    original = frame.copy(deep=True)
    function = INDICATORS[name]
    try:
        plan = build_call_plan(function, frame)
        direct = validate_indicator_result(function, function(*plan.args, **plan.kwargs))
        expected = encode_result(direct)
        interfaces = BASELINE_MANIFEST["indicators"][name]["interfaces"]

        if interfaces["accessor"]["status"] == "covered":
            accessor = frame.copy(deep=True).bta._call_indicator(name, **plan.additional_markets)
            compare_result(expected, accessor, path=f"{name}.accessor")

        if interfaces["pipeline"]["status"] == "covered":
            pipeline = IndicatorPipeline(f"property-{name}").add(name, **plan.additional_markets)
            pipeline.run(frame.copy(deep=True), show_progress=False)
            compare_result(
                expected,
                pipeline.get_result(name),
                path=f"{name}.pipeline",
            )
    except Exception as exc:
        pytest.fail(
            f"{name} violated its generated valid-OHLCV contract "
            f"(price_scale={price_scale}, volume_scale={volume_scale}, "
            f"timezone={timezone}): {type(exc).__name__}: {exc}"
        )

    pd.testing.assert_frame_equal(frame, original, check_exact=True)


def test_every_public_signature_rejects_unknown_parameters_or_is_reviewed() -> None:
    """Protect parameter validation without assuming indicator-specific ranges."""
    frame = deterministic_ohlcv()
    exclusions: dict[str, str] = {}

    for name, function in public_indicators().items():
        signature = inspect.signature(function)
        if any(
            parameter.kind is inspect.Parameter.VAR_KEYWORD
            for parameter in signature.parameters.values()
        ):
            exclusions[name] = "public signature deliberately accepts arbitrary keyword arguments"
            continue
        plan = build_call_plan(function, frame)
        with pytest.raises(TypeError):
            function(
                *plan.args,
                **plan.kwargs,
                __bamboo_ta_unknown_parameter__=True,
            )

    assert exclusions == {}, f"Review and document **kwargs exclusions: {exclusions}"


@given(value=st.floats(min_value=0.01, max_value=1_000_000, allow_nan=False, allow_infinity=False))
def test_constant_price_invariants(value: float) -> None:
    index = pd.date_range("2024-01-01", periods=128, tz="UTC", name="date")
    close = pd.Series(value, index=index, name="close")

    sma = bta.simple_moving_average(close, length=21)
    ema = bta.exponential_moving_average(close, length=21)
    atr = bta.average_true_range(close, close, close, length=14)
    bands = bta.bollinger_bands(close, length=20, std_dev=2)

    assert np.allclose(sma.dropna(), value, rtol=0, atol=1e-9)
    assert np.allclose(ema.dropna(), value, rtol=0, atol=1e-9)
    assert np.allclose(atr.dropna(), 0.0, rtol=0, atol=1e-9)
    finite_bands = bands.dropna()
    assert np.allclose(
        finite_bands.max(axis=1),
        finite_bands.min(axis=1),
        rtol=0,
        atol=1e-9,
    )


@given(gap=st.integers(min_value=30, max_value=96))
def test_representative_nan_gaps_preserve_index_and_output_contract(gap: int) -> None:
    frame = deterministic_ohlcv(128)
    frame.loc[frame.index[gap], ["open", "high", "low", "close", "volume"]] = np.nan

    results = {
        "simple_moving_average": bta.simple_moving_average(frame["close"]),
        "exponential_moving_average": bta.exponential_moving_average(frame["close"]),
        "average_true_range": bta.average_true_range(
            frame["high"], frame["low"], frame["close"]
        ),
        "bollinger_bands": bta.bollinger_bands(frame["close"]),
        "money_flow_index": bta.money_flow_index(
            frame["high"], frame["low"], frame["close"], frame["volume"]
        ),
        "on_balance_volume": bta.on_balance_volume(frame["close"], frame["volume"]),
    }
    indicators = public_indicators()
    for name, result in results.items():
        validate_indicator_result(indicators[name], result)
        assert result.index.equals(frame.index), name


@given(rows=st.integers(min_value=32, max_value=128))
def test_zero_volume_contract(rows: int) -> None:
    frame = deterministic_ohlcv(rows)
    zero_volume = pd.Series(0.0, index=frame.index, name="volume")
    for name, result in {
        "money_flow_index": bta.money_flow_index(
            frame["high"], frame["low"], frame["close"], zero_volume
        ),
        "on_balance_volume": bta.on_balance_volume(frame["close"], zero_volume),
    }.items():
        validate_indicator_result(public_indicators()[name], result)
        assert result.index.equals(frame.index), name


@given(shift=st.integers(min_value=1, max_value=30))
def test_mismatched_indexes_are_rejected(shift: int) -> None:
    frame = deterministic_ohlcv(128)
    shifted_low = frame["low"].copy()
    shifted_low.index = shifted_low.index + pd.Timedelta(days=shift)

    with pytest.raises(SeriesAlignmentError):
        bta.average_true_range(frame["high"], shifted_low, frame["close"])
    with pytest.raises(SeriesAlignmentError):
        bta.money_flow_index(
            frame["high"], shifted_low, frame["close"], frame["volume"]
        )


@given(
    values=st.lists(
        st.floats(
            min_value=-1_000,
            max_value=1_000,
            allow_nan=False,
            allow_infinity=False,
        ),
        min_size=64,
        max_size=64,
    ),
    infinite_position=st.one_of(st.none(), st.integers(min_value=0, max_value=63)),
)
def test_arbitrary_numeric_series_preserve_contract(
    values: list[float],
    infinite_position: int | None,
) -> None:
    series = pd.Series(values, index=pd.RangeIndex(64, name="row"), name="close")
    if infinite_position is not None:
        series.iloc[infinite_position] = np.inf
    for name, result in {
        "simple_moving_average": bta.simple_moving_average(series, length=10),
        "exponential_moving_average": bta.exponential_moving_average(series, length=10),
        "z_score": bta.z_score(series, window=20),
    }.items():
        validate_indicator_result(INDICATORS[name], result)
        assert result.index.equals(series.index), name


@given(rows=st.integers(min_value=0, max_value=13))
def test_short_history_returns_declared_warmup_sentinel(rows: int) -> None:
    frame = deterministic_ohlcv(32).iloc[:rows]
    assert bta.simple_moving_average(frame["close"], length=21) is None
    assert bta.exponential_moving_average(frame["close"], length=21) is None
    assert bta.average_true_range(
        frame["high"], frame["low"], frame["close"], length=14
    ) is None
    assert bta.bollinger_bands(frame["close"], length=20) is None
    assert bta.relative_strength_index(frame["close"], period=14) is None


def test_representative_negative_lookbacks_fail_explicitly() -> None:
    frame = deterministic_ohlcv(64)
    calls = (
        lambda: bta.simple_moving_average(frame["close"], length=-1),
        lambda: bta.exponential_moving_average(frame["close"], length=-1),
        lambda: bta.average_true_range(
            frame["high"], frame["low"], frame["close"], length=-1
        ),
        lambda: bta.bollinger_bands(frame["close"], length=-1),
        lambda: bta.relative_strength_index(frame["close"], period=-1),
    )
    for call in calls:
        with pytest.raises((TypeError, ValueError, ZeroDivisionError)):
            call()


def test_property_metadata_accounts_for_representative_properties() -> None:
    assert set(REPRESENTATIVE_PROPERTIES) == {
        "constant_price",
        "missing_values_preserve_result_contract",
        "zero_volume",
        "mismatched_indexes_are_rejected",
        "arbitrary_numeric_series",
        "short_history_and_invalid_lookback",
    }
    assert all(REPRESENTATIVE_PROPERTIES.values())
    assert set(DOMAIN_ASSUMPTIONS) == {
        "valid_ohlcv",
        "negative_price",
        "negative_volume",
        "nan_and_infinity",
        "short_history",
    }
