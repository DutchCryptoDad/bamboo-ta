"""Price weighted volume ribbon on closed candles."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def _ribbon(value: pd.Series, periods: tuple[int, ...]) -> tuple[pd.Series, ...]:
    """Evaluate all spans together with separate multiply and add operations.

    For notional values in the billions a fused multiply-add can change the
    fourth decimal. Keep the order explicit across pandas builds.
    """
    alpha = 2.0 / (np.asarray(periods, dtype=float) + 1)
    result = np.full((len(value), len(periods)), np.nan)
    current = None
    for i, observation in enumerate(value.to_numpy(dtype=float)):
        if np.isfinite(observation):
            current = (
                np.full(len(periods), observation)
                if current is None
                else (1 - alpha) * current + alpha * observation
            )
        if current is not None:
            result[i] = current
    return tuple(pd.Series(column, index=value.index) for column in result.T)


def price_weighted_volume_ribbon(
    close: pd.Series,
    volume: pd.Series,
    fast: int = 20,
    medium: int = 50,
    slow: int = 100,
    reference: int = 200,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Follow four exponential baselines of close times traded volume."""
    positive(fast=fast)
    positive(medium=medium)
    positive(slow=slow)
    positive(reference=reference)
    if any(
        verify_series(s, 1) is None
        for s in (
            close,
            volume,
        )
    ):
        return None
    close = close.astype(float)
    volume = volume.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    value = close * volume
    quick, middle, long_term, baseline = _ribbon(value, (fast, medium, slow, reference))
    table = pd.DataFrame(
        {
            "price_weighted_volume_ribbon_value": value,
            "price_weighted_volume_ribbon_quick": quick,
            "price_weighted_volume_ribbon_middle": middle,
            "price_weighted_volume_ribbon_long_term": long_term,
            "price_weighted_volume_ribbon_baseline": baseline,
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


price_weighted_volume_ribbon.__doc__ = """
Name:
    Price Weighted Volume Ribbon

Description:
    Follow four exponential baselines of close times traded volume.

Sources:
    PWV - Price Weighted Volume by Gokubro, Pine v5, revision 3201 (MPL-2.0).
    https://www.tradingview.com/script/K5iGcZKm-PWV-Price-Weighted-Volume/

Formula:
    value = close * volume
    quick = ema(value, fast)
    middle = ema(value, medium)
    long_term = ema(value, slow)
    baseline = ema(value, reference)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    value=0, quick=0, middle=0, long_term=0, baseline=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Follow four exponential baselines of close times traded volume.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - fast (int): Fast in bars. Positive integer. Default is 20.
    - medium (int): Medium in bars. Positive integer. Default is 50.
    - slow (int): Slow in bars. Positive integer. Default is 100.
    - reference (int): Reference in bars. Positive integer. Default is 200.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns price_weighted_volume_ribbon_value, price_weighted_volume_ribbon_quick, price_weighted_volume_ribbon_middle, price_weighted_volume_ribbon_long_term, price_weighted_volume_ribbon_baseline.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    price_weighted_volume_ribbon_value:
        Current value of close * volume.
    price_weighted_volume_ribbon_quick:
        Current value of ema(value, fast).
    price_weighted_volume_ribbon_middle:
        Current value of ema(value, medium).
    price_weighted_volume_ribbon_long_term:
        Current value of ema(value, slow).
    price_weighted_volume_ribbon_baseline:
        Current value of ema(value, reference).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['price_weighted_volume_ribbon_value', 'price_weighted_volume_ribbon_quick', 'price_weighted_volume_ribbon_middle', 'price_weighted_volume_ribbon_long_term', 'price_weighted_volume_ribbon_baseline']] = bta.price_weighted_volume_ribbon(df['close'], df['volume'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.price_weighted_volume_ribbon(fast=21, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("price_weighted_volume_ribbon", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(price_weighted_volume_ribbon)


if __name__ == "__main__":
    test()
