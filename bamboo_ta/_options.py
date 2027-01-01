"""Shared public indicator options. The omitted policy preserves legacy calls."""

import inspect
from functools import wraps

import pandas as pd

from .utils import apply_offset_and_fill, get_offset, resolve_fillna

# Filters, reductions and shape-changing functions have no candle output contract.
NON_CANDLE = frozenset(
    """
compounded_annual_growth_rate consecutive_count drop_na exhaustion_candles
exhaustion_lengths filter_by_dates linear_decay linear_growth month_to_date
pascals_triangle quarter_to_date same_length sharpe_ratio symmetric_triangle
volume_profile year_to_date
""".split()
)

# Explicit allowlist. A future parameter called 'period' need not be a lookback.
LENGTH_ALIASES = {
    **dict.fromkeys(
        """
    gaussian_channel hansen_heiken_ashi hull_moving_average least_squares_moving_average
    percent_price_channel price_channel range_filter rate_of_change relative_strength_index
    rolling_moving_average st_dev zero_exponential_moving_average zero_lag_exponential_moving_average
    """.split(),
        "period",
    ),
    **dict.fromkeys(
        """
    chaikin_money_flow dynamic_exhaustion_bars exhaustion_candles force_index
    kaufmans_adaptive_moving_average money_flow_index relative_volume stochastics_oscillator
    volume_weighted_average_price z_score
    """.split(),
        "window",
    ),
}

_FILL = bool | float | str | None
_OPTIONS = {"offset": (int, 0), "fillna": (_FILL, None), "prefix": (str, "")}


def validate_policy(value):
    if value is not None and type(value) is not bool:
        raise TypeError("lookahead must be True, False or None")


def validate_options(name, values):
    policy = values.get("lookahead")
    validate_policy(policy)
    if policy is not False:
        return
    if name in NON_CANDLE:
        raise ValueError(f"{name} has no per-candle lookahead=False mode")
    if values.get("fillna") in ("bfill", "backfill") or values.get("backfill"):
        raise ValueError("Backward fill is incompatible with lookahead=False")
    for key in ("centered", "include_chikou", "return_forecast"):
        if values.get(key):
            raise ValueError(f"{key}=True is incompatible with lookahead=False")
    if (
        name in {"increasing", "decreasing"}
        and values.get("strict")
        and int(values.get("length", 1)) > 1
        and int(values.get("drift", 1)) > 1
    ):
        raise ValueError(
            "Strict comparisons with drift > 1 can read future prices with lookahead=False"
        )
    for key, value in values.items():
        if key.endswith(("_shift", "_offset", "_lookback")) or key in {
            "offset",
            "drift",
            "lag",
            "signal",
            "mom",
            "period",
            "periods",
            "window",
            "length",
            "lookback",
            "pivot_right_bars",
            "pivot_left_bars",
            "lag_periods",
            "smooth",
            "impulse_lookback",
            "divergence_lookback",
        }:
            if value is not None and not isinstance(value, pd.Series) and float(value) < 0:
                raise ValueError(f"Negative {key} is incompatible with lookahead=False")


def _merge_alias(values, alias, target, *, error=TypeError):
    """Treat a null alias as omitted. Never guess between distinct values."""
    value = values.pop(alias, None)
    if value is None:
        return
    current = values.get(target)
    if current is None:
        values[target] = value
    elif current != value:
        raise error(f"Conflicting values for {target} and {alias}")


def normalize_alias(name, kwargs):
    """Normalize configuration before input binding or pipeline storage."""
    target = LENGTH_ALIASES.get(name)
    if target:
        _merge_alias(kwargs, "length", target)


def _merge_call(signature, args, kwargs, alias, target):
    """Include positional arguments when checking for conflicting spellings."""
    value = kwargs.pop(alias, None)
    if value is None:
        return args, kwargs
    bound = signature.bind_partial(*args, **kwargs)
    bound.arguments[alias] = value
    _merge_alias(bound.arguments, alias, target)
    return bound.args, bound.kwargs


def parameter_aliases(indicator: object) -> dict[str, str]:
    """Return alias-to-canonical names for a public function or bound accessor.

    A registry name selects the direct/pipeline convention. Exclude the keys
    from optimizer search spaces. The returned dictionary is a fresh copy.
    """
    if isinstance(indicator, str):
        from .strategy import public_indicator

        indicator = public_indicator(indicator)
    return dict(getattr(indicator, "__bta_aliases__", {}))


def _finish_series(series, offset, fillna):
    """Allow mixed numeric and text output across pandas 2 and 3."""
    if pd.api.types.is_string_dtype(series):
        if fillna is True:
            return apply_offset_and_fill(series, offset).fillna("")
        if fillna is not None and fillna is not False and not isinstance(fillna, str):
            # An explicit number alongside strings needs a mixed-type column.
            series = series.astype(object)
    return apply_offset_and_fill(series, offset, resolve_fillna(fillna))


def _finish(result, name, offset, fillna, prefix):
    if isinstance(result, tuple):
        return tuple(_finish(part, name, offset, fillna, prefix) for part in result)
    if result is None:
        return None
    if offset or (fillna is not None and fillna is not False):
        if isinstance(fillna, str) and fillna not in ("ffill", "bfill"):
            raise ValueError("Use ffill, bfill, a number, a boolean or None for fillna")
        if isinstance(result, pd.DataFrame):
            result = result.apply(_finish_series, args=(offset, fillna))
        else:
            result = _finish_series(result, offset, fillna)
    if prefix:
        start = prefix if prefix.endswith("_") else prefix + "_"
        if isinstance(result, pd.Series):
            return result.rename(start + str(result.name if result.name is not None else name))
        return result.add_prefix(start)
    return result


def _safe_call(function, bound):
    values = bound.arguments
    name = function.__name__
    if name == "detrended_price_oscillator":
        values["centered"] = False
    elif name == "ichimoku_cloud":
        values["include_chikou"] = False
    elif name in {"adaptive_harmonic_forecast", "tos_standard_deviation_all", "skew"}:
        from importlib import import_module

        return import_module(function.__module__)._causal(**values)
    elif name == "calculate_atr_stop_loss_take_profit":
        values["df"] = values["df"].copy()
    result = function(*bound.args, **bound.kwargs)
    if name == "volumatic_variable_index_dynamic_average" and result is not None:
        delay = max(0, int(values["pivot_right_bars"]))
        for column in ("pivot_high", "pivot_low"):
            result[column] = result[column].shift(delay, fill_value=0)
    return result


def _normalize_nullable(value):
    """Use IEEE NaN for nullable prices before NumPy comparisons and masks."""
    if isinstance(value, pd.Series) and isinstance(value.dtype, pd.Float64Dtype):
        return value.astype("float64")
    if isinstance(value, pd.DataFrame):
        columns = {
            key: "float64"
            for key, dtype in value.dtypes.items()
            if isinstance(dtype, pd.Float64Dtype)
        }
        if columns:
            return value.astype(columns)
    return value


def public_options(function):
    """Expose keyword-only options without changing positional binding or defaults."""
    name = function.__name__
    original = inspect.signature(function)
    parameters = original.parameters
    target = LENGTH_ALIASES.get(name)
    options = {} if name in NON_CANDLE else dict(_OPTIONS, lookahead=(bool | None, None))
    if target:
        options["length"] = (int | None, None)
    if not options:
        return function
    extra = {key: pair for key, pair in options.items() if key not in parameters}
    signature = original.replace(
        parameters=[
            p.replace(annotation=_FILL) if p.name == "fillna" else p for p in parameters.values()
        ]
        + [
            inspect.Parameter(key, inspect.Parameter.KEYWORD_ONLY, annotation=kind, default=default)
            for key, (kind, default) in extra.items()
        ]
    )

    @wraps(function)
    def call(*args, **kwargs):
        args = tuple(_normalize_nullable(value) for value in args)
        kwargs = {key: _normalize_nullable(value) for key, value in kwargs.items()}
        if target and "length" in kwargs:
            args, kwargs = _merge_call(signature, args, kwargs, "length", target)
        policy = kwargs.pop("lookahead", None) if "lookahead" in extra else None
        if policy is None and not extra.keys() & kwargs.keys():
            return function(*args, **kwargs)
        bound = signature.bind(*args, **kwargs)
        supplied = bound.arguments
        validate_options(name, dict(supplied, lookahead=policy))
        bound.apply_defaults()
        values = bound.arguments
        for key in extra:
            if key not in _OPTIONS:
                values.pop(key, None)
        post = {key: values.pop(key) for key in _OPTIONS}
        post["offset"] = get_offset(post["offset"])
        # Ichimoku offsets cross the boundary between history and projection.
        if name == "ichimoku_cloud":
            values["offset"] = post["offset"]
            post["offset"] = 0
        result = (
            _safe_call(function, bound)
            if policy is False
            else function(*bound.args, **bound.kwargs)
        )
        return _finish(result, name, **post)

    call.__bta_aliases__ = {"length": target} if target else {}
    descriptions = {
        "prefix": "Prefix for calculated output names.",
        "fillna": "Optional fill value or forward/backward fill method.",
        "offset": "Rows to shift after calculation.",
        "length": f"Alias for {target}. None is ignored. Both names must agree if set.",
        "lookahead": "False selects backtest mode. None preserves legacy behavior. True allows chart features.",
    }
    if call.__doc__:
        lines = "".join(f"    - {key} (optional): {descriptions[key]}\n" for key in extra)
        call.__doc__ = call.__doc__.replace("Parameters:\n", "Parameters:\n" + lines, 1)
    call.__signature__ = signature
    call.__annotations__ = dict(function.__annotations__)
    call.__annotations__.update({key: kind for key, (kind, _) in extra.items()})
    if "fillna" in parameters:
        call.__annotations__["fillna"] = _FILL
    return call


def accessor_alias(alias, target):
    """Recognize both names before a Python default obscures explicit arguments."""

    def decorate(method):
        signature = inspect.signature(method)

        @wraps(method)
        def call(*args, **kwargs):
            args, kwargs = _merge_call(signature, args, kwargs, alias, target)
            return method(*args, **kwargs)

        call.__bta_aliases__ = {alias: target}
        call.__signature__ = signature.replace(
            parameters=[
                *signature.parameters.values(),
                inspect.Parameter(
                    alias, inspect.Parameter.KEYWORD_ONLY, annotation=int, default=None
                ),
            ]
        )
        return call

    return decorate
