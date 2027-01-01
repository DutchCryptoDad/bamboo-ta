"""Gamma inspired walls on closed candles."""

import pandas as pd

from bamboo_ta._chart_windows import first
from bamboo_ta._pine_stats import ema as seeded_ema
from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def gamma_inspired_walls(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 50,
    atr_length: int = 14,
    multiplier: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Wrap an EMA with ATR walls and mark entry into the range. This is a price proxy without options data."""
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
    center = seeded_ema(close, length)
    width = multiplier * chart_atr(high, low, close, atr_length)
    upper = center + width
    lower = center - width
    inside = (close >= lower) & (close <= upper)
    entry = first(inside)
    table = pd.DataFrame(
        {
            "gamma_inspired_walls_center": center,
            "gamma_inspired_walls_upper": upper,
            "gamma_inspired_walls_lower": lower,
            "gamma_inspired_walls_entry": entry.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


gamma_inspired_walls.__doc__ = """
Name:
    Gamma Inspired Walls

Description:
    Wrap an EMA with ATR walls and mark entry into the range. This is a price proxy
    without options data.

Sources:
    Dynamic Gamma Inspired Indicator by guttimg, Pine v6, revision 179406 (MPL-2.0).
    https://www.tradingview.com/script/AOg24Kb7/

Formula:
    center = seeded_ema(close, length)
    width = multiplier * chart_atr(high, low, close, atr_length)
    upper = center + width
    lower = center - width
    inside = (close >= lower) & (close <= upper)
    entry = first(inside)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    center=49, upper=49, lower=49.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Wrap an EMA with ATR walls and mark entry into the range. This is a price proxy
    without options data.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 50.
    - atr_length (int): Atr length in bars. Positive integer. Default is 14.
    - multiplier (float): Nonnegative width or threshold multiplier. Default is 2.0.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns gamma_inspired_walls_center, gamma_inspired_walls_upper, gamma_inspired_walls_lower, gamma_inspired_walls_entry.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    gamma_inspired_walls_center:
        Current value of seeded_ema(close, length).
    gamma_inspired_walls_upper:
        Current value of center + width.
    gamma_inspired_walls_lower:
        Current value of center - width.
    gamma_inspired_walls_entry:
        1 when true, otherwise 0. first(inside).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['gamma_inspired_walls_center', 'gamma_inspired_walls_upper', 'gamma_inspired_walls_lower', 'gamma_inspired_walls_entry']] = bta.gamma_inspired_walls(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.gamma_inspired_walls(length=51, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("gamma_inspired_walls", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(gamma_inspired_walls)


if __name__ == "__main__":
    test()
