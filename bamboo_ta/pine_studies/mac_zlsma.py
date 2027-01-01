"""Mac zlsma on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_up, mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import linear
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def mac_zlsma(
    close: pd.Series,
    length: int = 21,
    smooth: int = 6,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare the zero-lag regression endpoint against a trailing simple trigger and mark the first crossing bar."""
    positive(length=length)
    positive(smooth=smooth)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    base = linear(close, length)
    line = 2 * base - linear(base, length)
    trigger = mean(line, smooth)
    bull = cross_up(line - trigger)
    bear = cross_up(trigger - line)
    table = pd.DataFrame(
        {
            "mac_zlsma_line": line,
            "mac_zlsma_trigger": trigger,
            "mac_zlsma_bull": bull.astype(int),
            "mac_zlsma_bear": bear.astype(int),
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


mac_zlsma.__doc__ = """
Name:
    Mac Zlsma

Description:
    Compare the zero-lag regression endpoint against a trailing simple trigger and mark
    the first crossing bar.

Sources:
    macZLSMA Overlay by veryfid, Pine v4, revision 208140 (MPL-2.0).
    https://www.tradingview.com/script/ZGwKOzBZ/

Formula:
    base = linear(close, length)
    line = 2 * base - linear(base, length)
    trigger = mean(line, smooth)
    bull = cross_up(line - trigger)
    bear = cross_up(trigger - line)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    line=40, trigger=45.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Compare the zero-lag regression endpoint against a trailing simple trigger and mark
    the first crossing bar.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 21.
    - smooth (int): Smooth in bars. Positive integer. Default is 6.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns mac_zlsma_line, mac_zlsma_trigger, mac_zlsma_bull, mac_zlsma_bear.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    mac_zlsma_line:
        Current value of 2 * base - linear(base, length).
    mac_zlsma_trigger:
        Current value of mean(line, smooth).
    mac_zlsma_bull:
        1 when true, otherwise 0. cross_up(line - trigger).
    mac_zlsma_bear:
        1 when true, otherwise 0. cross_up(trigger - line).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['mac_zlsma_line', 'mac_zlsma_trigger', 'mac_zlsma_bull', 'mac_zlsma_bear']] = bta.mac_zlsma(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.mac_zlsma(length=22, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("mac_zlsma", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(mac_zlsma)


if __name__ == "__main__":
    test()
