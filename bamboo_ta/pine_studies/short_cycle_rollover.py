"""Short cycle rollover on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_up, highest, lowest
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def short_cycle_rollover(
    close: pd.Series,
    length: int = 60,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Detect the first cross below a trailing maximum close. The source comparisons outside the inclusive close range can never trigger and are excluded."""
    positive(length=length)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    peak = highest(close, length)
    floor = lowest(close, length)
    short = cross_up(peak - close)
    table = pd.DataFrame(
        {
            "short_cycle_rollover_peak": peak,
            "short_cycle_rollover_floor": floor,
            "short_cycle_rollover_short": short.astype(int),
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


short_cycle_rollover.__doc__ = """
Name:
    Short Cycle Rollover

Description:
    Detect the first cross below a trailing maximum close. The source comparisons
    outside the inclusive close range can never trigger and are excluded.

Sources:
    Short-Only Cycle Indicator by PeakInvestmentStrategies, Pine v5, revision 210299 (MPL-2.0).
    https://www.tradingview.com/script/b7JWxpAN/

Formula:
    peak = highest(close, length)
    floor = lowest(close, length)
    short = cross_up(peak - close)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    peak=0, floor=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Detect the first cross below a trailing maximum close. The source comparisons
    outside the inclusive close range can never trigger and are excluded.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 60.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns short_cycle_rollover_peak, short_cycle_rollover_floor, short_cycle_rollover_short.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    short_cycle_rollover_peak:
        Current value of highest(close, length).
    short_cycle_rollover_floor:
        Current value of lowest(close, length).
    short_cycle_rollover_short:
        1 when true, otherwise 0. cross_up(peak - close).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['short_cycle_rollover_peak', 'short_cycle_rollover_floor', 'short_cycle_rollover_short']] = bta.short_cycle_rollover(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.short_cycle_rollover(length=61, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("short_cycle_rollover", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(short_cycle_rollover)


if __name__ == "__main__":
    test()
