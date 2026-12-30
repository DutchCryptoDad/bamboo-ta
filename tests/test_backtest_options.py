"""Cross-route contracts for legacy and explicit indicator policies."""

import copy
import inspect

import numpy as np
import pandas as pd
import pytest

import bamboo_ta as bta
from bamboo_ta._options import LENGTH_ALIASES, NON_CANDLE
from tools.indicator_baselines import build_call_plan, deterministic_ohlcv, public_indicators

INDICATORS = public_indicators()
CANDLES = sorted(INDICATORS.keys() - NON_CANDLE)
SPECIAL = {
    "adaptive_harmonic_forecast",
    "ichimoku_cloud",
    "detrended_price_oscillator",
    "tos_standard_deviation_all",
    "volumatic_variable_index_dynamic_average",
    "skew",
}


@pytest.fixture(scope="module")
def bars():
    return deterministic_ohlcv()


def call(name, bars, **options):
    function = INDICATORS[name]
    plan = build_call_plan(function, bars.copy())
    return function(*plan.args, **{**plan.kwargs, **options})


def same(left, right):
    if isinstance(left, tuple):
        assert len(left) == len(right)
        for x, y in zip(left, right):
            same(x, y)
    elif isinstance(left, pd.Series):
        pd.testing.assert_series_equal(left, right, rtol=0, atol=1e-9)
    elif isinstance(left, pd.DataFrame):
        pd.testing.assert_frame_equal(left, right, rtol=0, atol=1e-9)
    else:
        np.testing.assert_equal(left, right)


@pytest.mark.parametrize("name", CANDLES)
def test_common_options(name, bars):
    function = INDICATORS[name]
    signature = inspect.signature(function)
    assert {"prefix", "offset", "fillna", "lookahead"} <= signature.parameters.keys()
    assert signature.parameters["lookahead"].kind == inspect.Parameter.KEYWORD_ONLY
    assert signature.parameters["lookahead"].default is None
    original = call(name, bars)
    same(original, call(name, bars, lookahead=True))
    safe = call(name, bars, lookahead=False)
    if name not in SPECIAL:
        same(original, safe)
    result = call(name, bars, lookahead=False, prefix="trial", offset=2, fillna=0)
    for part in result if isinstance(result, tuple) else (result,):
        labels = [part.name] if isinstance(part, pd.Series) else part.columns
        assert all(label.startswith("trial_") for label in labels)
    for options in ({"offset": -1}, {"fillna": "bfill"}):
        with pytest.raises(ValueError, match="lookahead"):
            call(name, bars, lookahead=False, **options)


@pytest.mark.parametrize("name,parameter", sorted(LENGTH_ALIASES.items()))
def test_alias(name, parameter, bars):
    function = INDICATORS[name]
    plan = build_call_plan(function, bars.copy())
    original = dict(plan.kwargs)
    original.pop(parameter, None)
    value = 17
    expected = function(*plan.args, **copy.deepcopy(original), **{parameter: value})
    same(expected, function(*plan.args, **copy.deepcopy(original), length=value))
    assert bta.parameter_aliases(name) == bta.parameter_aliases(function) == {"length": parameter}
    for alias in (None, value):
        same(
            expected,
            function(*plan.args, **copy.deepcopy(original), **{parameter: value}, length=alias),
        )
    with pytest.raises(TypeError, match="Conflicting"):
        function(*plan.args, **original, **{parameter: value}, length=value + 1)


@pytest.mark.parametrize(
    "name",
    ["center_of_gravity", "chande_forecast_oscillator", "commodity_channel_index", "coppock_curve"],
)
def test_shift_once_then_fill(name, bars):
    raw = call(name, bars)
    same(call(name, bars, offset=2), raw.shift(4))
    for mode in (False, True):
        same(call(name, bars, lookahead=mode, offset=2), raw.shift(2))
        same(call(name, bars, lookahead=mode, offset=2, fillna=True), raw.shift(2).fillna(0))
        same(call(name, bars, lookahead=mode, offset=2, fillna="ffill"), raw.shift(2).ffill())


def test_independent_periods(bars):
    with pytest.raises(TypeError):
        bta.stochastic_rsi(bars.close, length=7)
    assert not np.allclose(
        bta.stochastic_rsi(bars.close, 7, 14).iloc[40],
        bta.stochastic_rsi(bars.close, 14, 7).iloc[40],
    )
    for function, defaults in [
        (bta.ichimoku_cloud, {"tenkan": 9, "kijun": 26, "senkou": 52}),
        (bta.stochastic_rsi, {"length_rsi": 14, "length_stoch": 14}),
        (bta.pmax, {"period": 10, "length": 20}),
    ]:
        params = inspect.signature(function).parameters
        for key, value in defaults.items():
            assert params[key].default == value


@pytest.mark.parametrize("name", sorted(SPECIAL))
def test_later_observations_cannot_change_history(name, bars):
    frame = bars.iloc[:350].copy()
    altered = frame.copy()
    altered.iloc[300:, :4] += 350
    options = (
        {"fit_lookback": 40, "extrapolation_bars": 4}
        if name == "adaptive_harmonic_forecast"
        else {}
    )

    def calculate(data, **kw):
        result = call(name, data, **options, **kw)
        return result[0] if isinstance(result, tuple) else result

    safe = calculate(frame, lookahead=False)
    same(safe.iloc[:300], calculate(frame.iloc[:300], lookahead=False))
    same(safe.iloc[:300], calculate(altered, lookahead=False).iloc[:300])
    if name in ("adaptive_harmonic_forecast", "tos_standard_deviation_all"):
        for end in (55, 101, 300, 350):
            same(safe.iloc[end - 1], calculate(frame.iloc[:end]).iloc[-1])
    elif name == "ichimoku_cloud":
        same(safe, calculate(frame, include_chikou=False))
    elif name == "detrended_price_oscillator":
        same(safe, calculate(frame, centered=False))
    elif name == "skew":
        same(safe, frame.close.rolling(30).apply(lambda s: s.skew()).rename("skew_30"))
    else:
        old = calculate(frame)
        for key in ("pivot_high", "pivot_low"):
            same(safe[key], old[key].shift(3, fill_value=0))


def test_conflicting_options_and_pipeline_policy(bars):
    p = bta.IndicatorPipeline(lookahead=False)
    for name, options in [
        ("relative_strength_index", {"lookahead": None}),
        ("relative_strength_index", {"lookahead": True}),
        ("range_filter", {"backfill": True}),
        ("alligator_bands", {"jaw_shift": -2}),
        ("cross_signals", {"trade_offset": -1}),
        ("average_true_range", {"offset": -1}),
        ("ichimoku_cloud", {"include_chikou": True}),
        ("detrended_price_oscillator", {"centered": True}),
        ("adaptive_harmonic_forecast", {"return_forecast": True}),
        ("volume_profile", {}),
    ]:
        with pytest.raises(ValueError, match="lookahead"):
            p.add(name, **options)
    with pytest.raises(TypeError):
        bta.IndicatorPipeline(lookahead=0)
    with pytest.raises(TypeError):
        bars.bta.relative_strength_index(period=7, length=8)
    with pytest.raises(TypeError):
        bta.relative_strength_index(bars.close, 14, length=7)


@pytest.mark.parametrize("parallel", [False, True])
def test_accessors_and_pipeline(bars, parallel):
    frame = bars.iloc[:310]
    p = bta.IndicatorPipeline(lookahead=False)
    p.add("relative_strength_index", length=7, prefix="fast")
    p.add("detrended_price_oscillator")
    p.add("ichimoku_cloud")
    p.add("tos_standard_deviation_all", length=20, column="high")
    out = p.run(frame, multiprocess=parallel, num_processes=2, show_progress=False)
    same(
        out["fast_RSI_7"],
        frame.bta.relative_strength_index(period=7, prefix="fast", lookahead=False),
    )
    same(
        p.get_result("detrended_price_oscillator"),
        bta.detrended_price_oscillator(frame.close, centered=False),
    )
    same(p.get_result("ichimoku_cloud"), frame.bta.ichimoku_cloud(lookahead=False))
    same(
        p.get_result("tos_standard_deviation_all"),
        frame.bta.tos_standard_deviation_all(length=20, column="high", lookahead=False),
    )
    assert "ICS_26" not in out
    assert out.index.equals(frame.index)
    for name, length in [("simple_moving_average", 20), ("exponential_moving_average", 12)]:
        same(getattr(frame.bta, name)(), INDICATORS[name](frame.close, length=length))
        same(getattr(frame.bta, name)(length=21), INDICATORS[name](frame.close))


@pytest.mark.parametrize("name", CANDLES)
def test_safe_history_for_registered_candles(name, bars):
    # Use a fixed threshold for scalar helpers. The baseline fixture otherwise
    # derives that input from the median of the supplied frame.
    fixed = {"value": 112.0} if name in {"cross_value", "is_above_value", "is_below_value"} else {}
    cut = 1050
    modified = bars.copy()
    modified.iloc[cut:, :4] += np.linspace(300, 500, len(bars) - cut)[:, None]
    modified.iloc[cut:, 4] *= 3

    def history(data):
        result = call(name, data, lookahead=False, **fixed)
        if isinstance(result, tuple):
            result = result[0]
        return result.iloc[:cut]

    expected = history(bars.iloc[:cut])
    same(expected, history(bars))
    same(expected, history(modified))


def test_guard_nondefault_lags_and_variadic_inputs(bars):
    for name in ("increasing", "decreasing"):
        with pytest.raises(ValueError, match="lookahead"):
            call(name, bars, strict=True, drift=2, length=5, lookahead=False)
    with pytest.raises(ValueError, match="lookahead"):
        call("two_pole_oscillator", bars, lag_periods=-4, lookahead=False)
    same(
        bta.nadaraya_watson_smoothers(bars.high, bars.low, bars.close, lookahead=False),
        bta.nadaraya_watson_smoothers(bars.close, high=bars.high, low=bars.low),
    )


def test_explicit_accessors_forward_prefix_and_policy(bars):
    from bamboo_ta.accessor import BambooTAAccessor

    for name in set(vars(BambooTAAccessor)) & set(CANDLES):
        method = getattr(bars.bta, name)
        with pytest.raises(ValueError, match="lookahead"):
            method(lookahead=False, offset=-1)
        result = method(prefix="btc", lookahead=False)
        labels = result.columns if isinstance(result, pd.DataFrame) else [result.name]
        assert all(label.startswith("btc_") for label in labels), name


def test_output_naming_and_text_fills(bars):
    raw = call("candlestick_patterns", bars, lookahead=False)
    for prefix in ("asset", "asset_"):
        filled = call(
            "candlestick_patterns", bars, lookahead=False, prefix=prefix, offset=1, fillna=True
        )
        assert list(filled.columns) == ["asset_" + col for col in raw]
        assert filled["asset_type"].iloc[0] == ""
        assert filled["asset_pattern"].iloc[0] == ""
    numeric = call("candlestick_patterns", bars, lookahead=False, offset=1, fillna=0)
    assert numeric["type"].iloc[0] == 0


@pytest.mark.parametrize("name", sorted(INDICATORS))
def test_optimizer_can_forward_all_signature_defaults(name, bars):
    function = INDICATORS[name]
    plan = build_call_plan(function, bars.copy())
    defaults = {
        key: param.default
        for key, param in inspect.signature(function).parameters.items()
        if param.default is not inspect.Parameter.empty
    }
    # Keep required inputs (including st_dev's period) and optional Series.
    expected = call(name, bars)
    same(expected, function(*plan.args, **{**defaults, **plan.kwargs}))
    aliases = bta.parameter_aliases(function)
    canonical = {key: value for key, value in defaults.items() if key not in aliases}
    if aliases:
        same(expected, function(*plan.args, **{**canonical, **plan.kwargs}))
    for alias, target in aliases.items():
        assert alias in defaults and target in inspect.signature(function).parameters
        assert target not in aliases


@pytest.mark.parametrize("name,parameter", sorted(LENGTH_ALIASES.items()))
def test_alias_discovery_and_positional_binding(name, parameter, bars):
    function = INDICATORS[name]
    method = getattr(bars.bta, name)
    aliases = bta.parameter_aliases(method)
    expected = {"period": "length"} if name == "relative_strength_index" else {"length": parameter}
    assert aliases == expected
    assert bta.parameter_aliases(name) == {"length": parameter}
    aliases.clear()
    assert bta.parameter_aliases(method) == expected

    plan = build_call_plan(function, bars.copy())
    params = dict(plan.kwargs, **{parameter: 17})
    bound = inspect.signature(function).bind(*plan.args, **params)
    bound.apply_defaults()
    # Three functions require their period to be passed by keyword.
    named = bound.kwargs
    named.pop("length")
    result = function(*copy.deepcopy(bound.args), **named)
    same(result, function(*copy.deepcopy(bound.args), **named, length=17))
    with pytest.raises(TypeError, match="Conflicting"):
        function(*bound.args, **named, length=19)
    with pytest.raises(TypeError, match="Conflicting"):
        bta.IndicatorPipeline().add(name, **{parameter: 17}, length=19)


def test_optimizer_routes_and_cache_keys(bars):
    for name in (
        "relative_strength_index",
        "dynamic_exhaustion_bars",
        "hansen_heiken_ashi",
        "money_flow_index",
    ):
        target = LENGTH_ALIASES[name]
        method = getattr(bars.bta, name)
        expected = method(**{target: 17})
        same(expected, method(**{target: 17}, length=17))
        with pytest.raises(TypeError, match="Conflicting"):
            method(**{target: 17}, length=19)
        for kwargs in (
            {"length": 17},
            {target: 17},
            {target: 17, "length": None},
            {target: 17, "length": 17},
        ):
            pipeline = bta.IndicatorPipeline().add(name, **kwargs)
            assert pipeline.indicators[0].params == {target: 17}
            pipeline.run(bars.copy(), show_progress=False)
            same(expected, pipeline.get_result(name))

    bands = bars.bta.bollinger_bands
    assert bta.parameter_aliases(bands) == {"std": "std_dev"}
    assert bta.parameter_aliases(bta.bollinger_bands) == {}
    same(bands(std=3), bands(std=3, std_dev=3))
    same(bands(std=3), bands(std=None, std_dev=3))
    same(
        bars.bta.relative_strength_index("close", 7, period=7),
        bta.relative_strength_index(bars.close, 7),
    )
    with pytest.raises(TypeError):
        bta.st_dev(bars.close, length=None)
    for name in ("pmax", "stochastic_rsi", "ichimoku_cloud"):
        assert not bta.parameter_aliases(name)
