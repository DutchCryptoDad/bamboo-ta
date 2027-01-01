"""One-step sizing arithmetic for linear instruments, excluding fees unless supplied."""

from __future__ import annotations

from decimal import Decimal

import numpy as np
import pandas as pd

from ._common import aligned, integer, positive, scalar, series


def fixed_fractional_size(
    equity: float, risk_fraction: float, entry: float, stop: float, multiplier: float = 1.0
) -> float:
    """Unsigned contracts risking equity times risk_fraction at stop. Excludes gaps and slippage."""
    distance = abs(positive(entry) - positive(stop))
    return (
        positive(equity)
        * scalar(risk_fraction, low=0, high=1)
        / (positive(distance) * positive(multiplier))
    )


def volatility_target_size(
    equity: float, price: float, realized_vol: float, target_vol: float, max_leverage: float = 1.0
) -> float:
    """Units at capped target-to-realized volatility leverage, with both volatilities on one horizon."""
    lev = min(positive(max_leverage), scalar(target_vol, low=0) / positive(realized_vol))
    return positive(equity) * lev / positive(price)


def atr_risk_size(
    equity: float, risk_fraction: float, atr: float, multiple: float = 2.0, multiplier: float = 1.0
) -> float:
    """Divide loss budget by a stop distance of multiple ATRs times contract multiplier."""
    return (
        positive(equity)
        * scalar(risk_fraction, low=0, high=1)
        / (positive(atr) * positive(multiple) * positive(multiplier))
    )


def fractional_kelly_size(win_probability: float, payoff: float, fraction: float = 0.5) -> float:
    """Nonnegative fraction of bankroll at risk under fixed binary net win-to-loss odds."""
    p = scalar(win_probability, low=0, high=1)
    return scalar(fraction, low=0, high=1) * max(0.0, p - (1 - p) / positive(payoff))


def risk_of_ruin_estimate(win_probability: float, capital_units: int) -> float:
    """Infinite-horizon gambler's ruin probability for independent equal-size +1 or -1 bets."""
    p = scalar(win_probability, low=0, high=1)
    n = integer(capital_units)
    return ((1 - p) / p) ** n if p > 0.5 else 1.0


def portfolio_heat(
    quantities: pd.Series, entries: pd.Series, stops: pd.Series, equity: float
) -> float:
    """Gross absolute entry-to-stop exposure divided by equity, one row per linear position."""
    aligned(quantities, entries, stops)
    return float(
        (series(quantities) * (series(entries) - series(stops))).abs().sum() / positive(equity)
    )


def leverage_cap(notional: float, equity: float, max_leverage: float = 1.0) -> float:
    """Clip signed requested notional to plus or minus equity times maximum leverage."""
    limit = positive(equity) * positive(max_leverage)
    return float(np.clip(scalar(notional), -limit, limit))


def margin_utilization(used_margin: float, equity: float) -> float:
    """Used margin divided by positive equity, possibly above one."""
    return scalar(used_margin, low=0) / positive(equity)


def liquidation_distance(mark: float, liquidation_price: float, side: int = 1) -> float:
    """Fractional adverse move to supplied liquidation level, negative if breached. Long +1, short -1."""
    if scalar(side) not in (-1, 1):
        raise ValueError("side must be +/-1")
    return float(side * (1 - scalar(liquidation_price, low=0) / positive(mark)))


def contract_notional(quantity: float, price: float, multiplier: float = 1.0) -> float:
    """Signed linear contract notional in quote units at price."""
    return scalar(quantity) * positive(price) * positive(multiplier)


def tick_value(tick_size: float, multiplier: float = 1.0, conversion_rate: float = 1.0) -> float:
    """Cash per tick per linear contract at the supplied quote-to-account conversion rate."""
    return positive(tick_size) * positive(multiplier) * positive(conversion_rate)


def position_rounding(quantity: float, step: float, minimum: float = 0.0) -> float:
    """Round signed quantity toward zero on a decimal lot grid. Return zero below minimum."""
    grid = Decimal(str(positive(step)))
    size = float((Decimal(str(scalar(quantity))) // grid) * grid)
    return size if abs(size) >= scalar(minimum, low=0) else 0.0
