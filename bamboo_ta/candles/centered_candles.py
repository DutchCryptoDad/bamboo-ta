"""Closed-candle Centered Candles calculation."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def centered_candles(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Average high, low and close offsets from each candle midpoint without moving observations in time."""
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
    mid = (high + low) / 2
    upper = mean(high - mid, length)
    lower = mean(low - mid, length)
    settlement = mean(close - mid, length)
    result = pd.DataFrame(
        {"cent_upper": upper, "cent_lower": lower, "cent_settlement": settlement}, index=high.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


centered_candles.__doc__ = """
Name:
    Centered Candles

Description:
    Average high, low and close offsets from each candle midpoint without moving observations
    in time.

Sources:
    Centered Candles 💜 by racer8, Pine v4, revision 180206 (MPL-2.0).
    https://www.tradingview.com/script/B74x9VAH/

Formula:
    mid = (high + low) / 2
    upper = mean(high - mid, length)
    lower = mean(low - mid, length)
    settlement = mean(close - mid, length)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: cent_upper=9, cent_lower=9, cent_settlement=9.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Average high, low and close offsets from each candle midpoint without moving observations
    in time. Read the current row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 10.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns cent_upper, cent_lower, cent_settlement.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    cent_upper:
        Value of upper on the current candle.
    cent_lower:
        Value of lower on the current candle.
    cent_settlement:
        Value of settlement on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['cent_upper', 'cent_lower', 'cent_settlement']] = bta.centered_candles(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.centered_candles(length=12, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("centered_candles", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(centered_candles)


if __name__ == "__main__":
    test()
