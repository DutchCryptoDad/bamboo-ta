"""Independent diagnostics for the two example export profiles, excluding the last bar."""

from __future__ import annotations

import argparse
from decimal import Decimal, localcontext
from pathlib import Path

import numpy as np
import pandas as pd

if __package__:
    from .validate_tradingview import read_export
else:
    from validate_tradingview import read_export

import bamboo_ta as bta


def replay_obv(frame: pd.DataFrame, length: int = 20) -> pd.Series:
    """Condition only on the first oscillator level. Predict all subsequent levels."""
    if length < 1 or frame.empty or not np.isfinite(frame["OBV"].iloc[0]):
        raise ValueError("Require a positive length and a finite initial oscillator")
    increments = np.sign(frame.close.diff()) * frame.volume
    levels = [float(frame["OBV"].iloc[0])]
    for flow in increments.iloc[1:]:
        levels.append((levels[-1] + flow) * (length - 1) / (length + 1))
    return pd.Series(levels, index=frame.index).iloc[1:]


def pine_divergence(line: pd.Series, price: pd.Series, *, bearish: bool):
    """Replay v4 strict five-bar extrema and regular events at confirmation."""
    if not line.index.equals(price.index):
        raise ValueError("Unaligned prices")
    sign = 1 if bearish else -1
    osc = line.to_numpy() * sign
    prices = price.to_numpy() * sign
    result = pd.DataFrame(False, index=line.index, columns=["pivot", "event"])
    previous = None
    for i in range(2, len(line) - 2):
        if osc[i] == 0 or not all(osc[i] > osc[i + j] for j in (-2, -1, 1, 2)):
            continue
        result.iat[i + 2, 0] = True
        # Same-side strict pivots are at least three bars apart.
        if previous is not None:
            result.iat[i + 2, 1] = prices[i] > prices[previous] and osc[i] < osc[previous]
        previous = i
    return result


def audit_bands(frame: pd.DataFrame) -> None:
    """Check both providers against a decimal population deviation on the same closes."""
    bands = bta.bollinger_bands(frame.close, stable=True)
    prices = list(map(Decimal, frame.close.astype(str)))
    expected = []
    with localcontext() as ctx:
        ctx.prec = 42
        for end in range(20, len(prices) + 1):
            window = prices[end - 20 : end]
            mean = sum(window) / 20
            width = 2 * (sum((x - mean) ** 2 for x in window) / 20).sqrt()
            expected.append([float(mean + width), float(mean - width)])
    for name, pair in [
        ("stable", bands[["bb_upper", "bb_lower"]]),
        ("chart", frame[["Upper", "Lower"]]),
    ]:
        errors = np.abs(pair.iloc[19:].to_numpy() - expected)
        print(
            name,
            "outside tolerance (upper, lower)",
            (~(errors <= 1e-9)).sum(axis=0),
            "max",
            errors.max(),
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("daily", type=Path)
    parser.add_argument("sample", type=Path)
    args = parser.parse_args()
    daily = read_export(args.daily, "1D").iloc[:-1]
    sample = read_export(args.sample, "4h").iloc[:-1]
    for label, frame in (("daily", daily), ("sample", sample)):
        print(label, "Bollinger vs decimal")
        audit_bands(frame)
    # A non-zero initial oscillator decays by 1 - EMA alpha at each step.
    cold = bta.on_balance_volume_oscillator(sample.close, sample.volume)
    resumed = cold + sample.OBV.iloc[0] * (19 / 21) ** np.arange(len(sample))
    print("Bamboo OBV conditioned max", (resumed - sample.OBV).iloc[1:].abs().max())
    error = (replay_obv(sample) - sample.OBV.iloc[1:]).abs()
    print(
        "OBV conditioned on row zero",
        len(error),
        "outside tolerance",
        (~error.le(1e-9)).sum(),
        "max",
        error.max(),
    )
    actual = bta.double_macd_x(daily.high, daily.low, daily.close)
    for side, label, price in (
        ("bearish", "Bajista", daily.high),
        ("bullish", "Alcista", daily.low),
    ):
        replay = pine_divergence(daily["MacD 515"], price, bearish=side == "bearish")
        pivots = daily[f"Divergencias {label}s"].notna().shift(2, fill_value=False)
        events = daily[f"Divergencia Regular {label}"].notna().shift(2, fill_value=False)
        # The first complete five-bar confirmation is at position four.
        print(
            side,
            "confirmed chart pivots",
            pivots.iloc[4:].sum(),
            "invalid",
            (pivots & ~replay["pivot"]).iloc[4:].sum(),
            "missing",
            (~pivots & replay["pivot"]).iloc[4:].sum(),
            "event mismatches vs chart",
            (events != replay.event).sum(),
            "vs Bamboo after 500",
            (actual[f"regular_{side}_div"] != replay.event).iloc[500:].sum(),
        )


if __name__ == "__main__":
    main()
