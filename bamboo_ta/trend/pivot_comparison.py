"""Closed-bar calculation for archive study 2289."""

import pandas as pd

from bamboo_ta._pine_series import compare_pivots, pivot
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def pivot_comparison(
    high: pd.Series,
    low: pd.Series,
    left: int = 3,
    right: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate pivot comparison."""
    positive(left=left, right=right)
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

    # Latest positive confirmed high and low and direction versus the preceding pivot.
    ph = pivot(high, left, right)
    pl = -pivot(-low, left, right)
    pc_high, pc_high_direction = compare_pivots(ph)
    pc_low, pc_low_direction = compare_pivots(pl)
    result = pd.DataFrame(
        {
            "pc_high": pc_high,
            "pc_low": pc_low,
            "pc_high_direction": pc_high_direction.astype(int),
            "pc_low_direction": pc_low_direction.astype(int),
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


pivot_comparison.__doc__ = """
Name:
    Pivot Comparison

Description:
    Closed-bar outputs for Pivot High/Low Comparison.
    First finite candle on the reference path (one-based):
    pc_high=13, pc_low=9.
    Event or state columns: pc_high_direction, pc_low_direction.

Sources:
    rmunoz, Pine Script v5, archive 2289, revision 2291.
    https://www.tradingview.com/script/oQr3PVh2-Pivot-High-Low-Comparison/

Formula:
    Latest positive confirmed high and low and direction versus the preceding pivot.

Availability:
    Leading missing rows on the default reference input: 12
    (pc_high); 27 (pc_low); 0 (pc_high_direction, pc_low_direction). A zero flag can precede
    valid inputs. Evaluate signals on closed candles.

Interpretation:
    Read pc_high alongside pc_low on the same row. The individual fields are described below.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - left (int): Left in bars. Default is 3.
    - right (int): Right in bars. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pc_high, pc_low, pc_high_direction, pc_low_direction.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    pc_high:
        pc high (Pivot Comparison). Access this field with result['pc_high'].
    pc_low:
        pc low (Pivot Comparison). Access this field with result['pc_low'].
    pc_high_direction:
        Calculation in local variables: pc_high_direction.astype(int)
    pc_low_direction:
        Calculation in local variables: pc_low_direction.astype(int)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['pc_high', 'pc_low', 'pc_high_direction', 'pc_low_direction']
    df[columns] = bta.pivot_comparison(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.pivot_comparison(left=5, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.pivot_comparison(df['high'], df['low'])
    feature = result['pc_high']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("pivot_comparison", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(pivot_comparison)


if __name__ == "__main__":
    test()
