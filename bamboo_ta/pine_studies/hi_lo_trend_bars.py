"""Hi lo trend bars on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def hi_lo_trend_bars(
    close: pd.Series,
    high_length: int = 15,
    low_length: int = 5,
    high_shift: float = 2.0,
    low_shift: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Shift rolling close extrema down by a fixed price amount. Both offsets use subtraction."""
    positive(high_length=high_length)
    positive(low_length=low_length)
    bounded(high_shift, 0)
    bounded(low_shift, 0)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    upper = highest(close, high_length) - high_shift
    lower = lowest(close, low_length) - low_shift
    table = pd.DataFrame(
        {"hi_lo_trend_bars_upper": upper, "hi_lo_trend_bars_lower": lower}, index=close.index
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


hi_lo_trend_bars.__doc__ = """
Name:
    Hi Lo Trend Bars

Description:
    Shift rolling close extrema down by a fixed price amount. Both offsets use
    subtraction.

Sources:
    Hi-Lo Trend Bars by trademasterf, Pine v5, revision 5706 (MPL-2.0).
    https://www.tradingview.com/script/BHCE3fPE/

Formula:
    upper = highest(close, high_length) - high_shift
    lower = lowest(close, low_length) - low_shift

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    upper=0, lower=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Shift rolling close extrema down by a fixed price amount. Both offsets use
    subtraction.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - high_length (int): High length in bars. Positive integer. Default is 15.
    - low_length (int): Low length in bars. Positive integer. Default is 5.
    - high_shift (float): Amount subtracted from the rolling high. Default is 2.0.
    - low_shift (float): Amount subtracted from the rolling low. Default is 2.0.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hi_lo_trend_bars_upper, hi_lo_trend_bars_lower.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    hi_lo_trend_bars_upper:
        Current value of highest(close, high_length) - high_shift.
    hi_lo_trend_bars_lower:
        Current value of lowest(close, low_length) - low_shift.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['hi_lo_trend_bars_upper', 'hi_lo_trend_bars_lower']] = bta.hi_lo_trend_bars(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.hi_lo_trend_bars(high_length=16, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("hi_lo_trend_bars", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(hi_lo_trend_bars)


if __name__ == "__main__":
    test()
