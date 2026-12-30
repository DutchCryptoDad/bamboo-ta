"""Closed-candle Raschke Compass calculation."""

import pandas as pd

from bamboo_ta._pine_series import roc
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def raschke_compass(
    close: pd.Series,
    length: int = 2,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Combine changes in percentage ROC with a prior-close momentum projection. Report the two chart direction rules as discrete events."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    rate = roc(close, length)
    momentum = close - close.shift(length)
    comparison = close.shift() + momentum
    bull = (rate > rate.shift()) & (close > comparison)
    bear = (rate < rate.shift()) & (close < comparison)
    result = pd.DataFrame(
        {
            "rcmp_rate": rate,
            "rcmp_comparison": comparison,
            "rcmp_bull": bull.astype(int),
            "rcmp_bear": bear.astype(int),
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


raschke_compass.__doc__ = """
Name:
    Raschke Compass

Description:
    Combine changes in percentage ROC with a prior-close momentum projection. Report the two
    chart direction rules as discrete events.

Sources:
    Indicator: Raschke Compase [xQT5] by xQT5, Pine v4, revision 168610 (MPL-2.0).
    https://www.tradingview.com/script/10AVuhor/

Formula:
    rate = roc(close, length)
    momentum = close - close.shift(length)
    comparison = close.shift() + momentum
    bull = (rate > rate.shift()) & (close > comparison)
    bear = (rate < rate.shift()) & (close < comparison)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: rcmp_rate=2, rcmp_comparison=2, rcmp_bull=0, rcmp_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Combine changes in percentage ROC with a prior-close momentum projection. Read the current
    row before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 2.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rcmp_rate, rcmp_comparison, rcmp_bull, rcmp_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    rcmp_rate:
        Value of rate on the current candle.
    rcmp_comparison:
        Value of comparison on the current candle.
    rcmp_bull:
        Event flag for bull (1 when true, otherwise 0).
    rcmp_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rcmp_rate', 'rcmp_comparison', 'rcmp_bull', 'rcmp_bear']] = bta.raschke_compass(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.raschke_compass(length=3, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("raschke_compass", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(raschke_compass)


if __name__ == "__main__":
    test()
