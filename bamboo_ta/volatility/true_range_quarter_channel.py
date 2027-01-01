"""Closed-candle True Range Quarter Channel calculation."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def true_range_quarter_channel(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 14,
    window: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Classify closes beyond the inner quarter boundaries of a two-ATR channel."""
    positive(length=length, window=window)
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
    center = mean(close, window)
    width = chart_atr(high, low, close, length)
    upper = center + width
    lower = center - width
    bull = close > center + width / 2
    bear = close < center - width / 2
    result = pd.DataFrame(
        {
            "trqc_upper": upper,
            "trqc_lower": lower,
            "trqc_bull": bull.astype(int),
            "trqc_bear": bear.astype(int),
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


true_range_quarter_channel.__doc__ = """
Name:
    True Range Quarter Channel

Description:
    Classify closes beyond the inner quarter boundaries of a two-ATR channel.

Sources:
    Deck@r True Range Index by AllanDecker, Pine v5, revision 171264 (MPL-2.0).
    https://www.tradingview.com/script/3EtHbWS0/

Formula:
    center = mean(close, window)
    width = chart_atr(high, low, close, length)
    upper = center + width
    lower = center - width
    bull = close > center + width / 2
    bear = close < center - width / 2

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: trqc_upper=19, trqc_lower=19, trqc_bull=0, trqc_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Classify closes beyond the inner quarter boundaries of a two-ATR channel. Read the current
    row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 14.
    - window (int): Window in bars. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns trqc_upper, trqc_lower, trqc_bull, trqc_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    trqc_upper:
        Value of upper on the current candle.
    trqc_lower:
        Value of lower on the current candle.
    trqc_bull:
        Event flag for bull (1 when true, otherwise 0).
    trqc_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['trqc_upper', 'trqc_lower', 'trqc_bull', 'trqc_bear']] = bta.true_range_quarter_channel(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.true_range_quarter_channel(length=16, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("true_range_quarter_channel", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(true_range_quarter_channel)


if __name__ == "__main__":
    test()
