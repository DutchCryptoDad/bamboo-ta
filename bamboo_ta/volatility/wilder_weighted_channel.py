"""Closed-candle Wilder Weighted Channel calculation."""

import pandas as pd

from bamboo_ta._pine_stats import weighted
from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def wilder_weighted_channel(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 34,
    atr_length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Offset separately weighted highs and lows by two and two and a half Wilder ATR units."""
    positive(length=length, atr_length=atr_length)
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
    unit = chart_atr(high, low, close, atr_length)
    upper = weighted(high, length) + 2 * unit
    lower = weighted(low, length) - 2 * unit
    outer_high = upper + unit / 2
    outer_low = lower - unit / 2
    result = pd.DataFrame(
        {
            "wwc_upper": upper,
            "wwc_lower": lower,
            "wwc_outer_high": outer_high,
            "wwc_outer_low": outer_low,
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


wilder_weighted_channel.__doc__ = """
Name:
    Wilder Weighted Channel

Description:
    Offset separately weighted highs and lows by two and two and a half Wilder ATR units.

Sources:
    Wilder&#039;s Channel by Bern0908, Pine v5, revision 207208 (MPL-2.0).
    https://www.tradingview.com/script/YQleHTiL/

Formula:
    unit = chart_atr(high, low, close, atr_length)
    upper = weighted(high, length) + 2 * unit
    lower = weighted(low, length) - 2 * unit
    outer_high = upper + unit / 2
    outer_low = lower - unit / 2

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: wwc_upper=33, wwc_lower=33, wwc_outer_high=33, wwc_outer_low=33.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Offset separately weighted highs and lows by two and two and a half Wilder ATR units. Read
    the current row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 34.
    - atr_length (int): Atr length in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns wwc_upper, wwc_lower, wwc_outer_high, wwc_outer_low.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    wwc_upper:
        Value of upper on the current candle.
    wwc_lower:
        Value of lower on the current candle.
    wwc_outer_high:
        Value of outer high on the current candle.
    wwc_outer_low:
        Value of outer low on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['wwc_upper', 'wwc_lower', 'wwc_outer_high', 'wwc_outer_low']] = bta.wilder_weighted_channel(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.wilder_weighted_channel(length=36, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("wilder_weighted_channel", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(wilder_weighted_channel)


if __name__ == "__main__":
    test()
