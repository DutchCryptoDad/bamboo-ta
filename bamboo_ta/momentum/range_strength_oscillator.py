"""Closed-candle Range Strength Oscillator calculation."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def range_strength_oscillator(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 13,
    period: int = 2,
    smoothing: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare average price change with average candle range and track its simple signal."""
    positive(length=length, period=period, smoothing=smoothing)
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
    value = ratio(mean(close - close.shift(period), length), mean(high - low, length))
    signal = mean(value, smoothing)
    result = pd.DataFrame({"rstr_value": value, "rstr_signal": signal}, index=high.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


range_strength_oscillator.__doc__ = """
Name:
    Range Strength Oscillator

Description:
    Compare average price change with average candle range and track its simple signal.

Sources:
    Indicator: Strength Oscillator [xQT5] by xQT5, Pine v4, revision 179193 (MPL-2.0).
    https://www.tradingview.com/script/ACq5pJAT/

Formula:
    value = ratio(mean(close - close.shift(period), length), mean(high - low, length))
    signal = mean(value, smoothing)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: rstr_value=14, rstr_signal=16.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Compare average price change with average candle range and track its simple signal. Read
    the current row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 13.
    - period (int): Period in bars. Default is 2.
    - smoothing (int): Smoothing in bars. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rstr_value, rstr_signal.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    rstr_value:
        Value of value on the current candle.
    rstr_signal:
        Value of signal on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rstr_value', 'rstr_signal']] = bta.range_strength_oscillator(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.range_strength_oscillator(length=15, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("range_strength_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(range_strength_oscillator)


if __name__ == "__main__":
    test()
