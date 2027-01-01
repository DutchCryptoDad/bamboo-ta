"""RSI Bands for closed candles."""

import pandas as pd

from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def rsi_bands(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 27,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare price against ATR-scaled zones labelled like RSI levels. The labels are approximate price zones."""
    positive(length=length)
    if any(
        verify_series(series, 1) is None
        for series in (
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
    # Center on EMA of OHLC4.
    basis = ema((open_ + high + low + close) / 4, length)
    width = chart_atr(high, low, close, length)
    values = basis - 3 * width, basis - width, basis, basis + width, basis + 3 * width
    result = pd.DataFrame(
        dict(zip(["rsib_20", "rsib_40", "rsib_50", "rsib_60", "rsib_80"], values, strict=True)),
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


rsi_bands.__doc__ = """
Name:
    RSI Bands

Description:
    Compare price against ATR-scaled zones labelled like RSI levels. The labels are
    approximate price zones.

Sources:
    RSI bands - JD by Duyck, Pine v5, revision 231736 (MPL-2.0).
    https://www.tradingview.com/script/toLO7Fdg-RSI-bands-JD/

Formula:
    Center on EMA of OHLC4. Add and subtract one and three Wilder ATRs. The center starts
    immediately and the bands need length bars.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    EMAs start at the first valid observation. Read warm-up behavior in Formula.
    Preserve initial missing values for comparisons.

Interpretation:
    Three ATR below center. Compare consecutive valid observations.

Parameters:
    - open_ (pd.Series): Aligned candle open values.
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Primary observation window or period. Default is 27.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rsib_20, rsib_40, rsib_50, rsib_60, rsib_80. Empty input returns
    None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    rsib_20:
        Three ATR below center.
    rsib_40:
        One ATR below center.
    rsib_50:
        Smoothed OHLC4.
    rsib_60:
        One ATR above center.
    rsib_80:
        Three ATR above center.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rsib_20', 'rsib_40', 'rsib_50', 'rsib_60', 'rsib_80']] = bta.rsi_bands(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.rsi_bands(df['open'], df['high'], df['low'], df['close'])
    feature = result['rsib_20']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.rsi_bands(length=29, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rsi_bands", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(rsi_bands)


if __name__ == "__main__":
    test()
