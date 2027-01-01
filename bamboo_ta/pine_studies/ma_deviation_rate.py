"""Ma deviation rate on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_up, mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def ma_deviation_rate(
    close: pd.Series,
    length: int = 20,
    threshold: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare the percentage deviation from a simple moving average to symmetric breakout levels."""
    positive(length=length)
    bounded(threshold, 0)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    basis = mean(close, length)
    rate = 100 * ratio(close, basis) - 100
    upper = cross_up(rate - threshold)
    lower = cross_up(-threshold - rate)
    table = pd.DataFrame(
        {
            "ma_deviation_rate_rate": rate,
            "ma_deviation_rate_upper": upper.astype(int),
            "ma_deviation_rate_lower": lower.astype(int),
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


ma_deviation_rate.__doc__ = """
Name:
    Ma Deviation Rate

Description:
    Compare the percentage deviation from a simple moving average to symmetric breakout
    levels.

Sources:
    Moving Average Deviation Rate with MA Type by FX365_Thailand, Pine v6, revision 215126 (MPL-2.0).
    https://www.tradingview.com/script/fJSGcXOp/

Formula:
    basis = mean(close, length)
    rate = 100 * ratio(close, basis) - 100
    upper = cross_up(rate - threshold)
    lower = cross_up(-threshold - rate)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    rate=19.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Compare the percentage deviation from a simple moving average to symmetric breakout
    levels.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 20.
    - threshold (float): Nonnegative threshold. Default is 2.0.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns ma_deviation_rate_rate, ma_deviation_rate_upper, ma_deviation_rate_lower.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    ma_deviation_rate_rate:
        Current value of 100 * ratio(close, basis) - 100.
    ma_deviation_rate_upper:
        1 when true, otherwise 0. cross_up(rate - threshold).
    ma_deviation_rate_lower:
        1 when true, otherwise 0. cross_up(-threshold - rate).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['ma_deviation_rate_rate', 'ma_deviation_rate_upper', 'ma_deviation_rate_lower']] = bta.ma_deviation_rate(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.ma_deviation_rate(length=21, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("ma_deviation_rate", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(ma_deviation_rate)


if __name__ == "__main__":
    test()
