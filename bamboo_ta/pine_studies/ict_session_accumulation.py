"""Ict session accumulation on closed candles."""

import pandas as pd

from bamboo_ta._pine_windows import bounded
from bamboo_ta.pine_studies._windows import initial_sum, lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def ict_session_accumulation(
    open_: pd.Series,
    close: pd.Series,
    initial_shift: float = 0.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Accumulate previous close minus current open and close minus open separately on the supplied timeframe. The first bar seeds each line."""
    bounded(initial_shift, 0)
    if any(
        verify_series(s, 1) is None
        for s in (
            open_,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    gap = initial_shift + initial_sum(lag(close) - open_)
    body = initial_sum(close - open_)
    table = pd.DataFrame(
        {"ict_session_accumulation_gap": gap, "ict_session_accumulation_body": body},
        index=open_.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


ict_session_accumulation.__doc__ = """
Name:
    Ict Session Accumulation

Description:
    Accumulate previous close minus current open and close minus open separately on the
    supplied timeframe. The first bar seeds each line.

Sources:
    ICT Professional Accumulation Distribution by SuspiciousAvocado, Pine v5, revision 231616 (MPL-2.0).
    https://www.tradingview.com/script/tjOY62bb/

Formula:
    gap = initial_shift + initial_sum(lag(close) - open_)
    body = initial_sum(close - open_)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    gap=0, body=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Accumulate previous close minus current open and close minus open separately on the
    supplied timeframe. The first bar seeds each line.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - initial_shift (float): Nonnegative initial shift. Default is 0.0.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns ict_session_accumulation_gap, ict_session_accumulation_body.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    ict_session_accumulation_gap:
        Current value of initial_shift + initial_sum(lag(close) - open_).
    ict_session_accumulation_body:
        Current value of initial_sum(close - open_).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['ict_session_accumulation_gap', 'ict_session_accumulation_body']] = bta.ict_session_accumulation(df['open'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.ict_session_accumulation(initial_shift=1.0, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("ict_session_accumulation", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(ict_session_accumulation)


if __name__ == "__main__":
    test()
