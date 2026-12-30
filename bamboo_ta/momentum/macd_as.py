"""MACD AS for closed candles."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def macd_as(
    close: pd.Series,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Filter the MACD histogram a second time to separate momentum from changes in momentum."""
    positive(fast=fast, slow=slow, signal=signal)
    if any(verify_series(series, 1) is None for series in (close,)):
        return None
    close = close.astype(float)
    # Subtract the signal EMA from fast minus slow EMA, then smooth that residual.
    spread = ema(close, fast) - ema(close, slow)
    residual = spread - ema(spread, signal)
    values = residual, ema(residual, signal)
    result = pd.DataFrame(
        dict(zip(["mas_value", "mas_signal"], values, strict=True)), index=close.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


macd_as.__doc__ = """
Name:
    MACD AS

Description:
    Filter the MACD histogram a second time to separate momentum from changes in momentum.

Sources:
    MACD-AS by LonesomeTheBlue, Pine v4, revision 193092 (MPL-2.0).
    https://www.tradingview.com/script/MHHBY0K7-MACD-AS/

Formula:
    Subtract the signal EMA from fast minus slow EMA, then smooth that residual. Both series
    start at zero on the first close.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    EMAs start at the first valid observation. Read warm-up behavior in Formula.
    Preserve initial missing values for comparisons.

Interpretation:
    Residual after the first signal filter. Compare consecutive valid observations.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - fast (int): Fast lookback. Default is 12.
    - slow (int): Slow lookback. Default is 26.
    - signal (int): Signal smoothing period. Default is 9.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns mas_value, mas_signal. Empty input returns None. A prefix adds
    prefix_ before each column.

Column meaning + practical usage:
    mas_value:
        Residual after the first signal filter.
    mas_signal:
        EMA of the residual.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['mas_value', 'mas_signal']] = bta.macd_as(df['close'])

    # Method 2: Inspect one output
    result = bta.macd_as(df['close'])
    feature = result['mas_value']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.macd_as(fast=14, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("macd_as", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(macd_as)


if __name__ == "__main__":
    test()
