"""Price exhaustion on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta.pine_studies._windows import ema, stoch
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def price_exhaustion(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    fast: int = 12,
    slow: int = 26,
    atr_length: int = 14,
    length: int = 14,
    smooth: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Multiply the MACD line in ATR units by smoothed stochastic location to weight momentum by price position."""
    positive(fast=fast)
    positive(slow=slow)
    positive(atr_length=atr_length)
    positive(length=length)
    positive(smooth=smooth)
    if any(
        verify_series(s, 1) is None
        for s in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    macd = ema(close, fast) - ema(close, slow)
    location = mean(stoch(close, high, low, length), smooth)
    score = ratio(macd, chart_atr(high, low, close, atr_length)) * location
    table = pd.DataFrame(
        {
            "price_exhaustion_macd": macd,
            "price_exhaustion_location": location,
            "price_exhaustion_score": score,
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


price_exhaustion.__doc__ = """
Name:
    Price Exhaustion

Description:
    Multiply the MACD line in ATR units by smoothed stochastic location to weight
    momentum by price position.

Sources:
    Price Exhaustion Indicator by profitprotrading, Pine v5, revision 1219 (MPL-2.0).
    https://www.tradingview.com/script/P4MrhRbk-Price-Exhaustion-Indicator/

Formula:
    macd = ema(close, fast) - ema(close, slow)
    location = mean(stoch(close, high, low, length), smooth)
    score = ratio(macd, chart_atr(high, low, close, atr_length)) * location

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    macd=0, location=2, score=13.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Multiply the MACD line in ATR units by smoothed stochastic location to weight
    momentum by price position.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - fast (int): Fast in bars. Positive integer. Default is 12.
    - slow (int): Slow in bars. Positive integer. Default is 26.
    - atr_length (int): Atr length in bars. Positive integer. Default is 14.
    - length (int): Length in bars. Positive integer. Default is 14.
    - smooth (int): Smooth in bars. Positive integer. Default is 3.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns price_exhaustion_macd, price_exhaustion_location, price_exhaustion_score.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    price_exhaustion_macd:
        Current value of ema(close, fast) - ema(close, slow).
    price_exhaustion_location:
        Current value of mean(stoch(close, high, low, length), smooth).
    price_exhaustion_score:
        Current value of ratio(macd, chart_atr(high, low, close, atr_length)) *
        location.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['price_exhaustion_macd', 'price_exhaustion_location', 'price_exhaustion_score']] = bta.price_exhaustion(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.price_exhaustion(fast=13, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("price_exhaustion", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(price_exhaustion)


if __name__ == "__main__":
    test()
