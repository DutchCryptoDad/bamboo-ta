"""Closed-bar Candle Pivot Stops calculation."""

import pandas as pd
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def candle_pivot_stops(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Candle Pivot Stops."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Shift typical price and candle range. Preserve the source labels with downside above and
    # upside below the pivot.
    pivot = (high + low + close).shift(length) / 3
    bar_range = (high - low).shift(length)
    values = (pivot, pivot + bar_range, pivot - bar_range)
    result = pd.DataFrame(
        dict(zip(["cps_pivot", "cps_downside", "cps_upside"], values, strict=True)),
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


candle_pivot_stops.__doc__ = """
Name:
    Candle Pivot Stops

Description:
    Shift typical price and candle range. Preserve the source labels with downside above and
    upside below the pivot.
    First non-missing values on the default reference path (one-based): cps_pivot=2, cps_downside=2, cps_upside=2.

Sources:
    Sabarijegan, Pine Script v5, archive 657, revision 657 (MPL-2.0).
    https://www.tradingview.com/script/U9mjGpvi-Candle-Pivot-and-Stop-Loss/

Formula:
    Shift typical price and candle range. Preserve the source labels with downside above and upside below the pivot.

Availability:
    Leading missing rows on the default reference input: 1
    (cps_pivot, cps_downside, cps_upside). A zero flag can precede valid inputs. Evaluate
    signals on closed candles.

Interpretation:
    The names preserve the original convention. Downside equals pivot plus range and upside
    equals pivot minus range. The default references the preceding candle.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 1.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns cps_pivot, cps_downside, cps_upside.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    cps_pivot:
        Calculation in local variables: (high + low + close).shift(length) / 3
    cps_downside:
        Calculation in local variables: pivot + bar_range
    cps_upside:
        Calculation in local variables: pivot - bar_range

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['cps_pivot', 'cps_downside', 'cps_upside']] = bta.candle_pivot_stops(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.candle_pivot_stops(length=3, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.candle_pivot_stops(df['high'], df['low'], df['close'])
    feature = result['cps_pivot']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("candle_pivot_stops", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(candle_pivot_stops)


if __name__ == "__main__":
    test()
