"""Closed-bar calculation for archive study 4815."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def value_chart(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate value chart."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            high,
            low,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)

    # Center each price on mean midpoint and divide by one fifth of average range.
    mid = mean((high + low) / 2, length)
    scale = 0.2 * mean(high - low, length)
    value_open = ratio(open_ - mid, scale)
    value_high = ratio(high - mid, scale)
    value_low = ratio(low - mid, scale)
    value_close = ratio(close - mid, scale)
    result = pd.DataFrame(
        {
            "value_open": value_open,
            "value_high": value_high,
            "value_low": value_low,
            "value_close": value_close,
        },
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


value_chart.__doc__ = """
Name:
    Value Chart

Description:
    Closed-bar outputs for Value chart.
    First finite candle on the reference path (one-based):
    value_open=5, value_high=5, value_low=5, value_close=5.

Sources:
    Neimad-openware, Pine Script v5, archive 4815, revision 4829.
    https://www.tradingview.com/script/sbOEojcE-Value-chart/

Formula:
    Center each price on mean midpoint and divide by one fifth of average range.

Availability:
    Leading missing rows on the default reference input: 4
    (value_open, value_high, value_low, value_close). A zero flag can precede valid inputs.
    Evaluate signals on closed candles.

Interpretation:
    Read value_open alongside value_high on the same row. The individual fields are described
    below.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 5.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns value_open, value_high, value_low, value_close.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    value_open:
        Calculation in local variables: ratio(open_ - mid, scale)
    value_high:
        Calculation in local variables: ratio(high - mid, scale)
    value_low:
        Calculation in local variables: ratio(low - mid, scale)
    value_close:
        Calculation in local variables: ratio(close - mid, scale)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['value_open', 'value_high', 'value_low', 'value_close']
    df[columns] = bta.value_chart(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.value_chart(length=7, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.value_chart(df['open'], df['high'], df['low'], df['close'])
    feature = result['value_open']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("value_chart", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(value_chart)


if __name__ == "__main__":
    test()
