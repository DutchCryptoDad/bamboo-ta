"""Closed-candle Price Deviation Reversal calculation."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import deviation, ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def price_deviation_reversal(
    close: pd.Series,
    length: int = 6,
    smoothing: int = 7,
    window: int = 13,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Smooth percentage EMA displacement and estimate outer reversal levels with population dispersion."""
    positive(length=length, smoothing=smoothing, window=window)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    value = ema((100 - 100 * ratio(ema(close, length), close)) * 1.5, smoothing)
    center = mean(value, window)
    spread = deviation(value, window)
    upper = center + 1.6 * spread
    lower = center - 1.6 * spread
    result = pd.DataFrame(
        {"pdr_value": value, "pdr_center": center, "pdr_upper": upper, "pdr_lower": lower},
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


price_deviation_reversal.__doc__ = """
Name:
    Price Deviation Reversal

Description:
    Smooth percentage EMA displacement and estimate outer reversal levels with population
    dispersion.

Sources:
    ETS Price Deviation Reversal Areas by EasyTradingSignals, Pine v5, revision 3197 (MPL-2.0).
    https://www.tradingview.com/script/8aJu3qLJ/

Formula:
    value = ema((100 - 100 * ratio(ema(close, length), close)) * 1.5, smoothing)
    center = mean(value, window)
    spread = deviation(value, window)
    upper = center + 1.6 * spread
    lower = center - 1.6 * spread

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: pdr_value=0, pdr_center=12, pdr_upper=12, pdr_lower=12.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Smooth percentage EMA displacement and estimate outer reversal levels with population
    dispersion. Read the current row before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 6.
    - smoothing (int): Smoothing in bars. Default is 7.
    - window (int): Window in bars. Default is 13.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pdr_value, pdr_center, pdr_upper, pdr_lower.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    pdr_value:
        Value of value on the current candle.
    pdr_center:
        Value of center on the current candle.
    pdr_upper:
        Value of upper on the current candle.
    pdr_lower:
        Value of lower on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['pdr_value', 'pdr_center', 'pdr_upper', 'pdr_lower']] = bta.price_deviation_reversal(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.price_deviation_reversal(length=8, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("price_deviation_reversal", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(price_deviation_reversal)


if __name__ == "__main__":
    test()
