"""Closed-candle Atr Momentum calculation."""

import pandas as pd

from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def atr_momentum(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    fast: int = 5,
    slow: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Identify volatility expansion when the short Wilder ATR exceeds its long counterpart."""
    positive(fast=fast, slow=slow)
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
    quick = chart_atr(high, low, close, fast)
    base = chart_atr(high, low, close, slow)
    expanding = quick > base
    result = pd.DataFrame(
        {"atrm_quick": quick, "atrm_base": base, "atrm_expanding": expanding.astype(int)},
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


atr_momentum.__doc__ = """
Name:
    Atr Momentum

Description:
    Identify volatility expansion when the short Wilder ATR exceeds its long counterpart.

Sources:
    ATR Momentum [QuantVue] by QuantVue, Pine v5, revision 1272 (MPL-2.0).
    https://www.tradingview.com/script/ycjeadf1/

Formula:
    quick = chart_atr(high, low, close, fast)
    base = chart_atr(high, low, close, slow)
    expanding = quick > base

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: atrm_quick=4, atrm_base=19, atrm_expanding=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Identify volatility expansion when the short Wilder ATR exceeds its long counterpart. Read
    the current row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - fast (int): Fast in bars. Default is 5.
    - slow (int): Slow in bars. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns atrm_quick, atrm_base, atrm_expanding.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    atrm_quick:
        Value of quick on the current candle.
    atrm_base:
        Value of base on the current candle.
    atrm_expanding:
        Event flag for expanding (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['atrm_quick', 'atrm_base', 'atrm_expanding']] = bta.atr_momentum(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.atr_momentum(fast=6, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("atr_momentum", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(atr_momentum)


if __name__ == "__main__":
    test()
