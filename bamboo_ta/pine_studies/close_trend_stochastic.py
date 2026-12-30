"""Close trend stochastic on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import stoch
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def close_trend_stochastic(
    close: pd.Series,
    length: int = 125,
    smooth: int = 5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Smooth the position of the close in its own trailing range and classify above 60 or below 40."""
    positive(length=length)
    positive(smooth=smooth)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    score = mean(stoch(close, close, close, length), smooth)
    bull = score > 60
    bear = score < 40
    table = pd.DataFrame(
        {
            "close_trend_stochastic_score": score,
            "close_trend_stochastic_bull": bull.astype(int),
            "close_trend_stochastic_bear": bear.astype(int),
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


close_trend_stochastic.__doc__ = """
Name:
    Close Trend Stochastic

Description:
    Smooth the position of the close in its own trailing range and classify above 60 or
    below 40.

Sources:
    Stochastic based on Closing Prices - Identify and Rank Trends by trendinvestorpro, Pine v4, revision 173481 (MPL-2.0).
    https://www.tradingview.com/script/5Aoz0yMh/

Formula:
    score = mean(stoch(close, close, close, length), smooth)
    bull = score > 60
    bear = score < 40

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    score=5.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Smooth the position of the close in its own trailing range and classify above 60 or
    below 40.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 125.
    - smooth (int): Smooth in bars. Positive integer. Default is 5.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns close_trend_stochastic_score, close_trend_stochastic_bull, close_trend_stochastic_bear.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    close_trend_stochastic_score:
        Current value of mean(stoch(close, close, close, length), smooth).
    close_trend_stochastic_bull:
        1 when true, otherwise 0. score > 60.
    close_trend_stochastic_bear:
        1 when true, otherwise 0. score < 40.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['close_trend_stochastic_score', 'close_trend_stochastic_bull', 'close_trend_stochastic_bear']] = bta.close_trend_stochastic(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.close_trend_stochastic(length=126, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("close_trend_stochastic", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(close_trend_stochastic)


if __name__ == "__main__":
    test()
