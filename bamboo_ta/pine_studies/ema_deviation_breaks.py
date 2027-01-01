"""Ema deviation breaks on closed candles."""

import pandas as pd

from bamboo_ta._chart_windows import first
from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_stats import ema as seeded_ema
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.pine_studies._windows import regime
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def ema_deviation_breaks(
    close: pd.Series,
    length: int = 25,
    window: int = 29,
    upper_mult: float = 1.31,
    lower_mult: float = 1.55,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Use asymmetric standard deviations of the EMA itself to set breakout thresholds. Retain the last direction inside the channel."""
    positive(length=length)
    positive(window=window)
    bounded(upper_mult, 0)
    bounded(lower_mult, 0)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    line = seeded_ema(close, length)
    width = deviation(line, window)
    upper = line + width * upper_mult
    lower = line - width * lower_mult
    direction = regime(close > upper, close < lower)
    buy = first(direction == 1)
    sell = first(direction == -1)
    table = pd.DataFrame(
        {
            "ema_deviation_breaks_line": line,
            "ema_deviation_breaks_upper": upper,
            "ema_deviation_breaks_lower": lower,
            "ema_deviation_breaks_direction": direction.astype(int),
            "ema_deviation_breaks_buy": buy.astype(int),
            "ema_deviation_breaks_sell": sell.astype(int),
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


ema_deviation_breaks.__doc__ = """
Name:
    Ema Deviation Breaks

Description:
    Use asymmetric standard deviations of the EMA itself to set breakout thresholds.
    Retain the last direction inside the channel.

Sources:
    Moving Average Standard Deviation | NickJoan by Nick_Joan, Pine v6, revision 235989 (MPL-2.0).
    https://www.tradingview.com/script/xaclj9wR/

Formula:
    line = seeded_ema(close, length)
    width = deviation(line, window)
    upper = line + width * upper_mult
    lower = line - width * lower_mult
    direction = regime(close > upper, close < lower)
    buy = first(direction == 1)
    sell = first(direction == -1)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    line=24, upper=52, lower=52.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Use asymmetric standard deviations of the EMA itself to set breakout thresholds.
    Retain the last direction inside the channel.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 25.
    - window (int): Window in bars. Positive integer. Default is 29.
    - upper_mult (float): Nonnegative upper mult. Default is 1.31.
    - lower_mult (float): Nonnegative lower mult. Default is 1.55.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns ema_deviation_breaks_line, ema_deviation_breaks_upper, ema_deviation_breaks_lower, ema_deviation_breaks_direction, ema_deviation_breaks_buy, ema_deviation_breaks_sell.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    ema_deviation_breaks_line:
        Current value of seeded_ema(close, length).
    ema_deviation_breaks_upper:
        Current value of line + width * upper_mult.
    ema_deviation_breaks_lower:
        Current value of line - width * lower_mult.
    ema_deviation_breaks_direction:
        1 when true, otherwise 0. regime(close > upper, close < lower).
    ema_deviation_breaks_buy:
        1 when true, otherwise 0. first(direction == 1).
    ema_deviation_breaks_sell:
        1 when true, otherwise 0. first(direction == -1).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['ema_deviation_breaks_line', 'ema_deviation_breaks_upper', 'ema_deviation_breaks_lower', 'ema_deviation_breaks_direction', 'ema_deviation_breaks_buy', 'ema_deviation_breaks_sell']] = bta.ema_deviation_breaks(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.ema_deviation_breaks(length=26, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("ema_deviation_breaks", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(ema_deviation_breaks)


if __name__ == "__main__":
    test()
