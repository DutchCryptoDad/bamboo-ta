"""Closed-candle Closing Volume Filter calculation."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def closing_volume_filter(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Separate two small close changes from high volume with a firm close."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    limit = chart_atr(high, low, close, length) * 0.2
    change = abs(close - close.shift())
    quiet = (change <= limit) & (change.shift() <= limit)
    active = (volume > 0) & (
        (volume >= mean(volume, 20) * 1.5)
        | (volume >= mean(volume.shift(), 3) * 1.5)
        | (volume >= mean(volume, 50) * 1.5)
    )
    pressure = active & ((close > close.shift()) | (close >= high - (high - low) * 0.25))
    result = pd.DataFrame(
        {"cvf_quiet": quiet.astype(int), "cvf_pressure": pressure.astype(int)}, index=high.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


closing_volume_filter.__doc__ = """
Name:
    Closing Volume Filter

Description:
    Separate two small close changes from high volume with a firm close.

Sources:
    Color Bar Based on Closing Range, ATR, and Volume by vssebuyungo, Pine v5, revision 187715 (MPL-2.0).
    https://www.tradingview.com/script/Hd68vwpN/

Formula:
    limit = chart_atr(high, low, close, length) * 0.2
    change = abs(close - close.shift())
    quiet = (change <= limit) & (change.shift() <= limit)
    active = (volume > 0) & ((volume >= mean(volume, 20) * 1.5) | (volume >=
    mean(volume.shift(), 3) * 1.5) | (volume >= mean(volume, 50) * 1.5))
    pressure = active & ((close > close.shift()) | (close >= high - (high - low) * 0.25))

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: cvf_quiet=0, cvf_pressure=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Separate two small close changes from high volume with a firm close. Read the current row
    before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns cvf_quiet, cvf_pressure.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    cvf_quiet:
        Event flag for quiet (1 when true, otherwise 0).
    cvf_pressure:
        Event flag for pressure (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['cvf_quiet', 'cvf_pressure']] = bta.closing_volume_filter(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.closing_volume_filter(length=16, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("closing_volume_filter", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(closing_volume_filter)


if __name__ == "__main__":
    test()
