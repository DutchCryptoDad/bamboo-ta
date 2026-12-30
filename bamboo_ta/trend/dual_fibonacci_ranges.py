"""Closed-bar Dual Fibonacci Ranges calculation."""

import pandas as pd
from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def dual_fibonacci_ranges(
    open_: pd.Series,
    close: pd.Series,
    long: int = 200,
    short: int = 100,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Dual Fibonacci Ranges."""
    positive(long=long, short=short)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    close = close.astype(float)
    # For each horizon interpolate from the minimum open to the maximum close. Column suffixes
    # are thousandths of the range.
    levels = []
    for window in (long, short):
        open_floor = lowest(open_, window)
        close_ceiling = highest(close, window)
        levels.extend(
            (
                open_floor + (close_ceiling - open_floor) * fraction
                for fraction in (0, 0.114, 0.236, 0.382, 0.5, 0.618, 0.786, 1)
            )
        )
    values = tuple(levels)
    result = pd.DataFrame(
        dict(
            zip(
                [
                    "dfr_long0",
                    "dfr_long114",
                    "dfr_long236",
                    "dfr_long382",
                    "dfr_long500",
                    "dfr_long618",
                    "dfr_long786",
                    "dfr_long1000",
                    "dfr_short0",
                    "dfr_short114",
                    "dfr_short236",
                    "dfr_short382",
                    "dfr_short500",
                    "dfr_short618",
                    "dfr_short786",
                    "dfr_short1000",
                ],
                values,
                strict=True,
            )
        ),
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


dual_fibonacci_ranges.__doc__ = """
Name:
    Dual Fibonacci Ranges

Description:
    For each horizon interpolate from the minimum open to the maximum close. Column suffixes
    are thousandths of the range.
    First non-missing values on the default reference path (one-based): dfr_long0=1, dfr_long114=1, dfr_long236=1, dfr_long382=1, dfr_long500=1, dfr_long618=1, dfr_long786=1, dfr_long1000=1, dfr_short0=1, dfr_short114=1, dfr_short236=1, dfr_short382=1, dfr_short500=1, dfr_short618=1, dfr_short786=1, dfr_short1000=1.

Sources:
    rareSnow99686, Pine Script v4, archive 4293, revision 4307 (MPL-2.0).
    https://www.tradingview.com/script/jRQoSvBB-FIBI/

Formula:
    For each horizon interpolate from the minimum open to the maximum close. Column suffixes are thousandths of the range.

Availability:
    Leading missing rows on the default reference input: 0
    (dfr_long0, dfr_long114, dfr_long236, dfr_long382, dfr_long500, dfr_long618, dfr_long786,
    dfr_long1000, dfr_short0, dfr_short114, dfr_short236, dfr_short382, dfr_short500,
    dfr_short618, dfr_short786, dfr_short1000). A zero flag can precede valid inputs. Evaluate
    signals on closed candles.

Interpretation:
    Long and short identify lookback windows. Suffix 114 means 11.4 percent from the lowest
    open toward the highest close. Suffixes 0 and 1000 identify the endpoints.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - long (int): Long in bars. Default is 200.
    - short (int): Short in bars. Default is 100.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dfr_long0, dfr_long114, dfr_long236, dfr_long382, dfr_long500, dfr_long618, dfr_long786, dfr_long1000, dfr_short0, dfr_short114, dfr_short236, dfr_short382, dfr_short500, dfr_short618, dfr_short786, dfr_short1000.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    dfr_long0:
        0% from the lowest open toward the highest close in the long window.
    dfr_long114:
        11.4% from the lowest open toward the highest close in the long window.
    dfr_long236:
        23.6% from the lowest open toward the highest close in the long window.
    dfr_long382:
        38.2% from the lowest open toward the highest close in the long window.
    dfr_long500:
        50% from the lowest open toward the highest close in the long window.
    dfr_long618:
        61.8% from the lowest open toward the highest close in the long window.
    dfr_long786:
        78.6% from the lowest open toward the highest close in the long window.
    dfr_long1000:
        100% from the lowest open toward the highest close in the long window.
    dfr_short0:
        0% from the lowest open toward the highest close in the short window.
    dfr_short114:
        11.4% from the lowest open toward the highest close in the short window.
    dfr_short236:
        23.6% from the lowest open toward the highest close in the short window.
    dfr_short382:
        38.2% from the lowest open toward the highest close in the short window.
    dfr_short500:
        50% from the lowest open toward the highest close in the short window.
    dfr_short618:
        61.8% from the lowest open toward the highest close in the short window.
    dfr_short786:
        78.6% from the lowest open toward the highest close in the short window.
    dfr_short1000:
        100% from the lowest open toward the highest close in the short window.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['dfr_long0', 'dfr_long114', 'dfr_long236', 'dfr_long382', 'dfr_long500', 'dfr_long618', 'dfr_long786', 'dfr_long1000', 'dfr_short0', 'dfr_short114', 'dfr_short236', 'dfr_short382', 'dfr_short500', 'dfr_short618', 'dfr_short786', 'dfr_short1000']] = bta.dual_fibonacci_ranges(df['open'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.dual_fibonacci_ranges(long=202, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.dual_fibonacci_ranges(df['open'], df['close'])
    feature = result['dfr_long0']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("dual_fibonacci_ranges", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(dual_fibonacci_ranges)


if __name__ == "__main__":
    test()
