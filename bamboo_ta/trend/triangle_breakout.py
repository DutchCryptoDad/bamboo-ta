"""Closed-candle Triangle Breakout calculation."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest, roc
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def triangle_breakout(
    close: pd.Series,
    length: int = 5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Check three nested prior close ranges for contraction before a rise of at least two percent."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    prior = close.shift()
    wide = highest(prior, 40) < 1.1 * lowest(prior, 40)
    middle = highest(prior, 20) < 1.07 * lowest(prior, 20)
    tight = highest(prior, length) < 1.03 * lowest(prior, length)
    setup = wide & middle & tight
    entry = setup & (roc(close, 1) >= 2)
    result = pd.DataFrame(
        {"trib_setup": setup.astype(int), "trib_entry": entry.astype(int)}, index=close.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


triangle_breakout.__doc__ = """
Name:
    Triangle Breakout

Description:
    Check three nested prior close ranges for contraction before a rise of at least two
    percent.

Sources:
    Triangle Breakout by ceyhun, Pine v4, revision 192765 (MPL-2.0).
    https://www.tradingview.com/script/Lz8yCKWd/

Formula:
    prior = close.shift()
    wide = highest(prior, 40) < 1.1 * lowest(prior, 40)
    middle = highest(prior, 20) < 1.07 * lowest(prior, 20)
    tight = highest(prior, length) < 1.03 * lowest(prior, length)
    setup = wide & middle & tight
    entry = setup & (roc(close, 1) >= 2)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: trib_setup=0, trib_entry=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Check three nested prior close ranges for contraction before a rise of at least two
    percent. Read the current row before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 5.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns trib_setup, trib_entry.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    trib_setup:
        Event flag for setup (1 when true, otherwise 0).
    trib_entry:
        Event flag for entry (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['trib_setup', 'trib_entry']] = bta.triangle_breakout(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.triangle_breakout(length=6, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("triangle_breakout", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(triangle_breakout)


if __name__ == "__main__":
    test()
