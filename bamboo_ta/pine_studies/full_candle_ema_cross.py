"""Full candle ema cross on closed candles."""

import pandas as pd

from bamboo_ta._chart_windows import first
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def full_candle_ema_cross(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 9,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Identify the first candle entirely below or entirely above an exponential average, including the wicks."""
    positive(length=length)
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
    entry = first(high < basis)
    exit_short = first(low > basis)
    table = pd.DataFrame(
        {
            "full_ema_basis": basis,
            "full_candle_ema_cross_entry": entry.astype(int),
            "full_candle_ema_cross_exit_short": exit_short.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


full_candle_ema_cross.__doc__ = """
Name:
    Full Candle Ema Cross

Description:
    Identify the first candle entirely below or entirely above an exponential average,
    including the wicks.

Sources:
    5m 9EMA Full-Candle Cross (Entry/Exit Highlights) by myttthew, Pine v5, revision 176850 (MPL-2.0).
    https://www.tradingview.com/script/89RgJEnI/

Formula:
    basis = ema(close, length)
    entry = first(high < basis)
    exit_short = first(low > basis)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    basis=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Identify the first candle entirely below or entirely above an exponential average,
    including the wicks.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 9.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns full_ema_basis, full_candle_ema_cross_entry, full_candle_ema_cross_exit_short.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    full_ema_basis:
        Current value of ema(close, length).
    full_candle_ema_cross_entry:
        1 when true, otherwise 0. first(high < basis).
    full_candle_ema_cross_exit_short:
        1 when true, otherwise 0. first(low > basis).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['full_ema_basis', 'full_candle_ema_cross_entry', 'full_candle_ema_cross_exit_short']] = bta.full_candle_ema_cross(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.full_candle_ema_cross(length=10, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("full_candle_ema_cross", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(full_candle_ema_cross)


if __name__ == "__main__":
    test()
