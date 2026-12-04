"""Reviewed domain metadata for Bamboo-TA property tests.

Exact numerical expectations remain in the authoritative baseline corpus. This
module defines which representative indicators receive additional mathematical
edge properties and records domain assumptions that must not be generalized to
all 267 public functions.
"""

from __future__ import annotations


REPRESENTATIVE_PROPERTIES: dict[str, tuple[str, ...]] = {
    "constant_price": (
        "simple_moving_average",
        "exponential_moving_average",
        "average_true_range",
        "bollinger_bands",
    ),
    "missing_values_preserve_result_contract": (
        "simple_moving_average",
        "exponential_moving_average",
        "average_true_range",
        "bollinger_bands",
        "money_flow_index",
        "on_balance_volume",
    ),
    "zero_volume": (
        "money_flow_index",
        "on_balance_volume",
    ),
    "mismatched_indexes_are_rejected": (
        "average_true_range",
        "money_flow_index",
    ),
    "arbitrary_numeric_series": (
        "simple_moving_average",
        "exponential_moving_average",
        "z_score",
    ),
    "short_history_and_invalid_lookback": (
        "simple_moving_average",
        "exponential_moving_average",
        "average_true_range",
        "bollinger_bands",
        "relative_strength_index",
    ),
}


DOMAIN_ASSUMPTIONS = {
    "valid_ohlcv": (
        "finite numeric open/high/low/close values with high >= max(open, close), "
        "low <= min(open, close), and finite non-negative volume"
    ),
    "negative_price": (
        "not a universal market-data domain; exercised only by indicators whose "
        "mathematics explicitly permit an arbitrary numeric Series"
    ),
    "negative_volume": "invalid market data and therefore not a universal property input",
    "nan_and_infinity": (
        "behavior is indicator-specific; representative families cover NaN gaps, "
        "while exact per-indicator behavior remains frozen by calculation baselines"
    ),
    "short_history": (
        "verify_series may intentionally return None before an indicator's warm-up; "
        "this is not treated as a universal tabular-output requirement"
    ),
}
