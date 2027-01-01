"""Normalized momentum on closed candles."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import lag, scaled_move
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def normalized_momentum(
    close: pd.Series,
    fast: int = 14,
    slow: int = 28,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Normalize close changes to their own trailing momentum ranges on two horizons. Resolve zero-width ranges to zero."""
    positive(fast=fast)
    positive(slow=slow)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    short_move = close - lag(close, fast)
    long_move = close - lag(close, slow)
    quick = scaled_move(short_move, fast)
    signal = scaled_move(long_move, slow)
    table = pd.DataFrame(
        {"normalized_momentum_quick": quick, "normalized_momentum_signal": signal},
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


normalized_momentum.__doc__ = """
Name:
    Normalized Momentum

Description:
    Normalize close changes to their own trailing momentum ranges on two horizons.
    Resolve zero-width ranges to zero.

Sources:
    Normalized Momentum by rauser, Pine v5, revision 205057 (MPL-2.0).
    https://www.tradingview.com/script/WamiLzB6/

Formula:
    short_move = close - lag(close, fast)
    long_move = close - lag(close, slow)
    quick = scaled_move(short_move, fast)
    signal = scaled_move(long_move, slow)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    quick=14, signal=28.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Normalize close changes to their own trailing momentum ranges on two horizons.
    Resolve zero-width ranges to zero.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - fast (int): Fast in bars. Positive integer. Default is 14.
    - slow (int): Slow in bars. Positive integer. Default is 28.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns normalized_momentum_quick, normalized_momentum_signal.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    normalized_momentum_quick:
        Current value of scaled_move(short_move, fast).
    normalized_momentum_signal:
        Current value of scaled_move(long_move, slow).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['normalized_momentum_quick', 'normalized_momentum_signal']] = bta.normalized_momentum(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.normalized_momentum(fast=15, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("normalized_momentum", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(normalized_momentum)


if __name__ == "__main__":
    test()
