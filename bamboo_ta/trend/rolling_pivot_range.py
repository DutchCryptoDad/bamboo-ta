"""Closed-bar Rolling Pivot Range calculation."""

import pandas as pd
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def rolling_pivot_range(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Rolling Pivot Range."""
    positive(length=length)
    if any(
        verify_series(series, 1) is None
        for series in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Use lagged typical price and its reflection across the pivot from the high-low midpoint.
    # Require two consecutive closes beyond the respective lines. The lines may reverse order.
    pivot = (high + low + close).shift(length) / 3
    midpoint = (high + low).shift(length) / 2
    reflection = 2 * pivot - midpoint
    above = close > reflection
    below = close < midpoint
    values = (pivot, reflection, midpoint, above & above.shift(), below & below.shift())
    result = pd.DataFrame(
        dict(
            zip(["rpr_pivot", "rpr_high", "rpr_low", "rpr_long", "rpr_short"], values, strict=True)
        ),
        index=high.index,
    )
    for column in ["rpr_long", "rpr_short"]:
        result[column] = result[column].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


rolling_pivot_range.__doc__ = """
Name:
    Rolling Pivot Range

Description:
    Use lagged typical price and its reflection across the pivot from the high-low midpoint.
    Require two consecutive closes beyond the respective lines. The lines may reverse order.
    First non-missing values on the default reference path (one-based): rpr_pivot=4, rpr_high=4, rpr_low=4, rpr_long=1, rpr_short=1.

Sources:
    Sabarijegan, Pine Script v5, archive 636, revision 636 (MPL-2.0).
    https://www.tradingview.com/script/XHukXhvD-Three-Candle-Rolling-Pivot-Range/

Formula:
    Use lagged typical price and its reflection across the pivot from the high-low midpoint. Require two consecutive closes beyond the respective lines. The lines may reverse order.

Availability:
    Leading missing rows on the default reference input: 3
    (rpr_pivot, rpr_high, rpr_low); 0 (rpr_long, rpr_short). A zero flag can precede valid
    inputs. Evaluate signals on closed candles.

Interpretation:
    The high line is twice the lagged pivot minus the midpoint. The low line is the midpoint.
    Long and short can overlap when lines reverse. With length 3, the first two-bar
    confirmation is possible at bar 5.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rpr_pivot, rpr_high, rpr_low, rpr_long, rpr_short.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    rpr_pivot:
        Calculation in local variables: (high + low + close).shift(length) / 3
    rpr_high:
        Calculation in local variables: 2 * pivot - midpoint
    rpr_low:
        Calculation in local variables: (high + low).shift(length) / 2
    rpr_long:
        Calculation in local variables: above & above.shift()
    rpr_short:
        Calculation in local variables: below & below.shift()

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rpr_pivot', 'rpr_high', 'rpr_low', 'rpr_long', 'rpr_short']] = bta.rolling_pivot_range(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.rolling_pivot_range(length=5, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.rolling_pivot_range(df['high'], df['low'], df['close'])
    feature = result['rpr_pivot']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rolling_pivot_range", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(rolling_pivot_range)


if __name__ == "__main__":
    test()
