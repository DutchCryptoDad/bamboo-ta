"""Dual center squeeze on closed candles."""

import pandas as pd

from bamboo_ta._chart_windows import raw_span
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.pine_studies._windows import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def dual_center_squeeze(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 20,
    multiplier: float = 2.0,
    factor: float = 1.5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Require both SMA-based Bollinger bounds inside a Keltner channel centered on an EMA with exponentially smoothed true range."""
    positive(length=length)
    bounded(multiplier, 0)
    bounded(factor, 0)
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
    basis = mean(close, length)
    center = ema(close, length)
    bb = multiplier * deviation(close, length)
    kc = factor * ema(raw_span(high, low, close), length)
    upper = center + kc - basis - bb
    lower = basis - bb - center + kc
    squeeze = (upper >= 0) & (lower >= 0)
    table = pd.DataFrame(
        {
            "dual_center_squeeze_upper": upper,
            "dual_center_squeeze_lower": lower,
            "dual_center_squeeze_squeeze": squeeze.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


dual_center_squeeze.__doc__ = """
Name:
    Dual Center Squeeze

Description:
    Require both SMA-based Bollinger bounds inside a Keltner channel centered on an EMA
    with exponentially smoothed true range.

Sources:
    BB-Keltner Squeeze-FVBO-2.0 by juanc2316, Pine v4, revision 191389 (MPL-2.0).
    https://www.tradingview.com/script/KqtrEiQS/

Formula:
    basis = mean(close, length)
    center = ema(close, length)
    bb = multiplier * deviation(close, length)
    kc = factor * ema(raw_span(high, low, close), length)
    upper = center + kc - basis - bb
    lower = basis - bb - center + kc
    squeeze = (upper >= 0) & (lower >= 0)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    upper=19, lower=19.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Require both SMA-based Bollinger bounds inside a Keltner channel centered on an EMA
    with exponentially smoothed true range.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 20.
    - multiplier (float): Nonnegative width or threshold multiplier. Default is 2.0.
    - factor (float): Nonnegative factor. Default is 1.5.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dual_center_squeeze_upper, dual_center_squeeze_lower, dual_center_squeeze_squeeze.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    dual_center_squeeze_upper:
        Current value of center + kc - basis - bb.
    dual_center_squeeze_lower:
        Current value of basis - bb - center + kc.
    dual_center_squeeze_squeeze:
        1 when true, otherwise 0. (upper >= 0) & (lower >= 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['dual_center_squeeze_upper', 'dual_center_squeeze_lower', 'dual_center_squeeze_squeeze']] = bta.dual_center_squeeze(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.dual_center_squeeze(length=21, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("dual_center_squeeze", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(dual_center_squeeze)


if __name__ == "__main__":
    test()
