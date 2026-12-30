"""Closed-candle Effective Velocity calculation."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def effective_velocity(
    close: pd.Series,
    length: int = 100,
    smoothing: int = 2,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Double smooth close velocity to compare its turns with price. No automatic divergence pairing."""
    positive(length=length, smoothing=smoothing)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    velocity = ema(ema(close - close.shift(), length), smoothing)
    result = pd.DataFrame({"efv_velocity": velocity}, index=close.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


effective_velocity.__doc__ = """
Name:
    Effective Velocity

Description:
    Double smooth close velocity to compare its turns with price. No automatic divergence
    pairing.

Sources:
    Effective Divergence Indicator by Trader_ph, Pine v4, revision 190758 (MPL-2.0).
    https://www.tradingview.com/script/KJIRZP35/

Formula:
    velocity = ema(ema(close - close.shift(), length), smoothing)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: efv_velocity=1.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Double smooth close velocity to compare its turns with price. Read the current row before
    applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 100.
    - smoothing (int): Smoothing in bars. Default is 2.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns efv_velocity.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    efv_velocity:
        Value of velocity on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['efv_velocity']] = bta.effective_velocity(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.effective_velocity(length=102, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("effective_velocity", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(effective_velocity)


if __name__ == "__main__":
    test()
