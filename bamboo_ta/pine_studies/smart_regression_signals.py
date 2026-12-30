"""Smart regression signals on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_up
from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.pine_studies._windows import linear
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def smart_regression_signals(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 100,
    multiplier: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Center population-deviation bands on the trailing regression endpoint. Test close crosses and wick breaks separately."""
    positive(length=length)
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
    center = linear(close, length)
    distance = multiplier * deviation(close, length)
    upper = center + distance
    lower = center - distance
    bull = cross_up(close - center)
    bear = cross_up(center - close)
    upper_touch = cross_up(high - upper)
    lower_touch = cross_up(lower - low)
    table = pd.DataFrame(
        {
            "smart_regression_signals_center": center,
            "smart_regression_signals_upper": upper,
            "smart_regression_signals_lower": lower,
            "smart_regression_signals_bull": bull.astype(int),
            "smart_regression_signals_bear": bear.astype(int),
            "smart_regression_signals_upper_touch": upper_touch.astype(int),
            "smart_regression_signals_lower_touch": lower_touch.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


smart_regression_signals.__doc__ = """
Name:
    Smart Regression Signals

Description:
    Center population-deviation bands on the trailing regression endpoint. Test close
    crosses and wick breaks separately.

Sources:
    Smart Trend Signal with Bands [wjdtks255] by wjdtks255, Pine v6, revision 234887 (MPL-2.0).
    https://www.tradingview.com/script/weypLBjD/

Formula:
    center = linear(close, length)
    distance = multiplier * deviation(close, length)
    upper = center + distance
    lower = center - distance
    bull = cross_up(close - center)
    bear = cross_up(center - close)
    upper_touch = cross_up(high - upper)
    lower_touch = cross_up(lower - low)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    center=99, upper=99, lower=99.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Center population-deviation bands on the trailing regression endpoint. Test close
    crosses and wick breaks separately.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 100.
    - multiplier (float): Nonnegative width or threshold multiplier. Default is 2.0.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns smart_regression_signals_center, smart_regression_signals_upper, smart_regression_signals_lower, smart_regression_signals_bull, smart_regression_signals_bear, smart_regression_signals_upper_touch, smart_regression_signals_lower_touch.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    smart_regression_signals_center:
        Current value of linear(close, length).
    smart_regression_signals_upper:
        Current value of center + distance.
    smart_regression_signals_lower:
        Current value of center - distance.
    smart_regression_signals_bull:
        1 when true, otherwise 0. cross_up(close - center).
    smart_regression_signals_bear:
        1 when true, otherwise 0. cross_up(center - close).
    smart_regression_signals_upper_touch:
        1 when true, otherwise 0. cross_up(high - upper).
    smart_regression_signals_lower_touch:
        1 when true, otherwise 0. cross_up(lower - low).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['smart_regression_signals_center', 'smart_regression_signals_upper', 'smart_regression_signals_lower', 'smart_regression_signals_bull', 'smart_regression_signals_bear', 'smart_regression_signals_upper_touch', 'smart_regression_signals_lower_touch']] = bta.smart_regression_signals(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.smart_regression_signals(length=101, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("smart_regression_signals", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(smart_regression_signals)


if __name__ == "__main__":
    test()
