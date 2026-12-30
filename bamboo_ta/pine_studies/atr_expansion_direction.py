"""Atr expansion direction on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta.pine_studies._windows import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def atr_expansion_direction(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 50,
    atr_length: int = 14,
    multiplier: float = 1.2,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Require ATR above its scaled rolling average and classify direction relative to an exponential trend."""
    positive(length=length)
    positive(atr_length=atr_length)
    bounded(multiplier, 0)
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
    basis = ema(close, length)
    unit = chart_atr(high, low, close, atr_length)
    threshold = multiplier * mean(unit, atr_length)
    active = unit > threshold
    bull = active & (close > basis)
    bear = active & (close < basis)
    table = pd.DataFrame(
        {
            "atr_expansion_basis": basis,
            "atr_expansion_unit": unit,
            "atr_expansion_threshold": threshold,
            "atr_expansion_direction_bull": bull.astype(int),
            "atr_expansion_direction_bear": bear.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


atr_expansion_direction.__doc__ = """
Name:
    Atr Expansion Direction

Description:
    Require ATR above its scaled rolling average and classify direction relative to an
    exponential trend.

Sources:
    Adaptive Volatility Trend Filter AI PANDAHEN by pandahen, Pine v5, revision 173952 (MPL-2.0).
    https://www.tradingview.com/script/5bkYP2gS/

Formula:
    basis = ema(close, length)
    unit = chart_atr(high, low, close, atr_length)
    threshold = multiplier * mean(unit, atr_length)
    active = unit > threshold
    bull = active & (close > basis)
    bear = active & (close < basis)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    basis=0, unit=13, threshold=26.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Require ATR above its scaled rolling average and classify direction relative to an
    exponential trend.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 50.
    - atr_length (int): Atr length in bars. Positive integer. Default is 14.
    - multiplier (float): Nonnegative width or threshold multiplier. Default is 1.2.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns atr_expansion_basis, atr_expansion_unit, atr_expansion_threshold, atr_expansion_direction_bull, atr_expansion_direction_bear.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    atr_expansion_basis:
        Current value of ema(close, length).
    atr_expansion_unit:
        Current value of chart_atr(high, low, close, atr_length).
    atr_expansion_threshold:
        Current value of multiplier * mean(unit, atr_length).
    atr_expansion_direction_bull:
        1 when true, otherwise 0. active & (close > basis).
    atr_expansion_direction_bear:
        1 when true, otherwise 0. active & (close < basis).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['atr_expansion_basis', 'atr_expansion_unit', 'atr_expansion_threshold', 'atr_expansion_direction_bull', 'atr_expansion_direction_bear']] = bta.atr_expansion_direction(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.atr_expansion_direction(length=51, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("atr_expansion_direction", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(atr_expansion_direction)


if __name__ == "__main__":
    test()
