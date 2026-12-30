"""Closed-bar calculation for archive study 5700."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest, since
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def high_low_cycles(
    high: pd.Series,
    low: pd.Series,
    length: int = 55,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate high low cycles."""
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

    # Bars since the rolling low fell minus bars since the rolling high rose.
    hl_cycles = since(lowest(low, length).diff() < 0) - since(highest(high, length).diff() > 0)
    result = pd.DataFrame(
        {
            "hl_cycles": hl_cycles,
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


high_low_cycles.__doc__ = """
Name:
    High Low Cycles

Description:
    Closed-bar outputs for Cycles.
    First finite candle on the reference path (one-based):
    hl_cycles=40.

Sources:
    csmottola71, Pine Script v4, archive 5700, revision 5720.
    https://www.tradingview.com/script/9P8HFYc3-Cycles/

Formula:
    Bars since the rolling low fell minus bars since the rolling high rose.

Availability:
    Leading missing rows on the default reference input: 17
    (hl_cycles). A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Use hl_cycles as the High Low Cycles output. Compare consecutive valid observations on the
    original candle index.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Default is 55.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hl_cycles.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    hl_cycles:
        Calculation in local variables: since(lowest(low, length).diff() < 0) -
        since(highest(high, length).diff() > 0)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['hl_cycles']
    df[columns] = bta.high_low_cycles(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.high_low_cycles(length=57, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.high_low_cycles(df['high'], df['low'])
    feature = result['hl_cycles']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("high_low_cycles", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(high_low_cycles)


if __name__ == "__main__":
    test()
