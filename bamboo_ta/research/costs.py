"""Transparent one-step cost assumptions for linear orders. Rates use decimal fractions."""

from __future__ import annotations

import numpy as np
import pandas as pd

from ._common import aligned, positive, scalar, series, times


def fee_ledger(notional: pd.Series, rate: float) -> pd.DataFrame:
    """Charge rate on absolute traded amounts. Negative rate represents a rebate."""
    fees = series(notional).abs() * scalar(rate)
    return pd.DataFrame({"fee": fees, "cumulative_fee": fees.cumsum()})


def funding_accrual(notional: pd.Series, rates: pd.Series) -> pd.Series:
    """Cash cost at each funding timestamp. Positive rate means signed longs pay and shorts receive."""
    aligned(notional, rates)
    return (series(notional) * series(rates)).rename("funding_accrual")


def borrow_cost(borrowed: float, annual_rate: float, days: float, basis: float = 365.0) -> float:
    """Simple interest expense on constant borrowed balance under supplied day-count basis."""
    return (
        scalar(borrowed, low=0) * scalar(annual_rate, low=0) * scalar(days, low=0) / positive(basis)
    )


def execution_shortfall(quantity: float, arrival: float, fill: float, fees: float = 0.0) -> float:
    """Filled-order shortfall in cash versus arrival price. Quantity is negative for sales."""
    return scalar(quantity) * (positive(fill) - positive(arrival)) + scalar(fees)


def spread_cost(quantity: float, bid: float, ask: float) -> float:
    """One-way aggressive fill cost versus mid, ignoring depth."""
    return abs(scalar(quantity)) * scalar(positive(ask) - positive(bid), low=0) / 2


def square_root_impact(
    quantity: float, market_volume: float, volatility: float, coefficient: float = 1.0
) -> float:
    """Model fractional impact magnitude as coefficient times volatility times square-root participation.

    Volume and volatility must cover the same horizon. Calibrate coefficient separately.
    """
    return (
        scalar(coefficient, low=0)
        * scalar(volatility, low=0)
        * float(np.sqrt(participation_rate(quantity, market_volume)))
    )


def participation_rate(quantity: float, market_volume: float) -> float:
    """Absolute order size divided by reference market volume, in matching units."""
    return abs(scalar(quantity)) / positive(market_volume)


def break_even_move(entry_rate: float, exit_rate: float) -> float:
    """Fractional long price increase to cover proportional fees at entry and exit."""
    if scalar(exit_rate, low=0) >= 1:
        raise ValueError("Exit rate must be below one")
    return (1 + scalar(entry_rate, low=0)) / (1 - exit_rate) - 1


def turnover_cost(weights: pd.Series, previous: pd.Series, rate: float) -> float:
    """Cost as a NAV fraction using all absolute weight changes, charging both buys and sells."""
    aligned(weights, previous)
    return float((series(weights) - series(previous)).abs().sum() * scalar(rate, low=0))


def capacity_estimate(market_volume: float, participation: float) -> float:
    """Maximum order quantity under the chosen participation fraction in volume units."""
    return scalar(market_volume, low=0) * scalar(participation, low=0, high=1)


def fill_ratio(requested: float, filled: float) -> float:
    """Nonnegative filled amount divided by requested size. Values above one reveal overfills."""
    return scalar(filled, low=0) / positive(requested)


def queue_wait_time(submitted: pd.DatetimeIndex, executed: pd.DatetimeIndex) -> pd.Series:
    """Elapsed seconds to execution for positionally paired filled orders, indexed by submission."""
    if len(times(submitted, False)) != len(times(executed, False)) or (executed < submitted).any():
        raise ValueError("Check paired execution times")
    return pd.Series(
        (executed - submitted).total_seconds(), index=submitted, name="queue_wait_time"
    )
