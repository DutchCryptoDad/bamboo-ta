"""Closed-candle Max Gain Loss calculation."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def max_gain_loss(
    high: pd.Series,
    low: pd.Series,
    length: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Measure percentage excursions from trailing extremes and express them on reverse bases. Both losses are magnitudes."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    floor = lowest(low, length)
    peak = highest(high, length)
    gain = 100 * ratio(high - floor, floor)
    loss = 100 * ratio(peak - low, peak)
    adjusted_gain = 100 * ratio(gain, 100 + gain)
    adjusted_loss = 100 * ratio(loss, 100 - loss)
    result = pd.DataFrame(
        {
            "mgl_gain": gain,
            "mgl_loss": loss,
            "mgl_adjusted_gain": adjusted_gain,
            "mgl_adjusted_loss": adjusted_loss,
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


max_gain_loss.__doc__ = """
Name:
    Max Gain Loss

Description:
    Measure percentage excursions from trailing extremes and express them on reverse bases.
    Both losses are magnitudes.

Sources:
    Max Gain by Skipper86, Pine v4, revision 187886 (MPL-2.0).
    https://www.tradingview.com/script/Hl4UHEB9/

Formula:
    floor = lowest(low, length)
    peak = highest(high, length)
    gain = 100 * ratio(high - floor, floor)
    loss = 100 * ratio(peak - low, peak)
    adjusted_gain = 100 * ratio(gain, 100 + gain)
    adjusted_loss = 100 * ratio(loss, 100 - loss)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: mgl_gain=0, mgl_loss=0, mgl_adjusted_gain=0, mgl_adjusted_loss=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Measure percentage excursions from trailing extremes and express them on reverse bases.
    Read the current row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Default is 30.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns mgl_gain, mgl_loss, mgl_adjusted_gain, mgl_adjusted_loss.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    mgl_gain:
        Value of gain on the current candle.
    mgl_loss:
        Value of loss on the current candle.
    mgl_adjusted_gain:
        Value of adjusted gain on the current candle.
    mgl_adjusted_loss:
        Value of adjusted loss on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['mgl_gain', 'mgl_loss', 'mgl_adjusted_gain', 'mgl_adjusted_loss']] = bta.max_gain_loss(df['high'], df['low'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.max_gain_loss(length=32, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("max_gain_loss", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(max_gain_loss)


if __name__ == "__main__":
    test()
