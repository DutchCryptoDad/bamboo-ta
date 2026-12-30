"""Closed-bar Rolling Range Midpoint calculation for Expansion 004."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def rolling_range_midpoint(
    high: pd.Series,
    low: pd.Series,
    length: int = 24,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Rolling Range Midpoint."""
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

    # Track partial-window extremes and their halfway price from the first candle.
    rrm_high = highest(high, length)
    rrm_low = lowest(low, length)
    rrm_mid = (rrm_high + rrm_low) / 2
    result = pd.DataFrame(
        {
            "rrm_high": rrm_high,
            "rrm_low": rrm_low,
            "rrm_mid": rrm_mid,
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


rolling_range_midpoint.__doc__ = """
Name:
    Rolling Range Midpoint

Description:
    Track partial-window extremes and their halfway price from the first candle.
    First non-missing values on the default reference path (one-based): rrm_high=1, rrm_low=1, rrm_mid=1.

Sources:
    king_mob, Pine Script v4, archive 121536, revision 219258 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/j15si9wz_Rolling%20Local%20Min_Max%20w_%2050%25.pine

Formula:
    Track partial-window extremes and their halfway price from the first candle.

Availability:
    Leading missing rows on the default reference input: 0
    (rrm_high, rrm_low, rrm_mid). A zero flag can precede valid inputs. Evaluate signals on
    closed candles.

Interpretation:
    Read rrm_high alongside rrm_low on the same row. The individual fields are described
    below.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Default is 24.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rrm_high, rrm_low, rrm_mid.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    rrm_high:
        Calculation in local variables: highest(high, length)
    rrm_low:
        Calculation in local variables: lowest(low, length)
    rrm_mid:
        Calculation in local variables: (rrm_high + rrm_low) / 2

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rrm_high', 'rrm_low', 'rrm_mid']] = bta.rolling_range_midpoint(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.rolling_range_midpoint(length=27, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.rolling_range_midpoint(df['high'], df['low'])
    feature = result['rrm_high']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rolling_range_midpoint", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(rolling_range_midpoint)


if __name__ == "__main__":
    test()
