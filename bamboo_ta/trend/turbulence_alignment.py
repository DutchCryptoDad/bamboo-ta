"""Closed-candle Turbulence Alignment calculation."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def turbulence_alignment(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare the ordering of three simple averages at one, three and six times the base length."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    quick = mean(close, length)
    medium = mean(close, 3 * length)
    slow = mean(close, 6 * length)
    bull = (quick > medium) & (medium > slow)
    bear = (quick < medium) & (medium < slow)
    result = pd.DataFrame(
        {
            "tal_quick": quick,
            "tal_medium": medium,
            "tal_slow": slow,
            "tal_bull": bull.astype(int),
            "tal_bear": bear.astype(int),
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


turbulence_alignment.__doc__ = """
Name:
    Turbulence Alignment

Description:
    Compare the ordering of three simple averages at one, three and six times the base length.

Sources:
    Turbulence with direction by lockeyj, Pine v4, revision 189277 (MPL-2.0).
    https://www.tradingview.com/script/Iz4cJVeF/

Formula:
    quick = mean(close, length)
    medium = mean(close, 3 * length)
    slow = mean(close, 6 * length)
    bull = (quick > medium) & (medium > slow)
    bear = (quick < medium) & (medium < slow)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: tal_quick=19, tal_medium=59, tal_slow=119, tal_bull=0, tal_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Compare the ordering of three simple averages at one, three and six times the base length.
    Read the current row before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns tal_quick, tal_medium, tal_slow, tal_bull, tal_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    tal_quick:
        Value of quick on the current candle.
    tal_medium:
        Value of medium on the current candle.
    tal_slow:
        Value of slow on the current candle.
    tal_bull:
        Event flag for bull (1 when true, otherwise 0).
    tal_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['tal_quick', 'tal_medium', 'tal_slow', 'tal_bull', 'tal_bear']] = bta.turbulence_alignment(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.turbulence_alignment(length=22, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("turbulence_alignment", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(turbulence_alignment)


if __name__ == "__main__":
    test()
