"""Directional candle streaks on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import lag, runs
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def directional_candle_streaks(
    close: pd.Series,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Count consecutive higher and lower closes with a signed convention. Equal closes reset both counts."""
    positive(length=length)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    positive_run = runs(close > lag(close))
    negative_run = -runs(close < lag(close))
    up_mean = mean(positive_run, length)
    down_mean = mean(negative_run, length)
    table = pd.DataFrame(
        {
            "directional_candle_streaks_positive_run": positive_run.astype(int),
            "directional_candle_streaks_negative_run": negative_run.astype(int),
            "candle_runs_up_mean": up_mean,
            "candle_runs_down_mean": down_mean,
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


directional_candle_streaks.__doc__ = """
Name:
    Directional Candle Streaks

Description:
    Count consecutive higher and lower closes with a signed convention. Equal closes
    reset both counts.

Sources:
    Consecutive positive/negative candles by fbaghyari, Pine v5, revision 4129 (MPL-2.0).
    https://www.tradingview.com/script/2EEGL1rG-Consecutive-positive-negative-candles/

Formula:
    positive_run = runs(close > lag(close))
    negative_run = -runs(close < lag(close))
    up_mean = mean(positive_run, length)
    down_mean = mean(negative_run, length)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    up_mean=9, down_mean=9.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Count consecutive higher and lower closes with a signed convention. Equal closes
    reset both counts.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 10.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns directional_candle_streaks_positive_run, directional_candle_streaks_negative_run, candle_runs_up_mean, candle_runs_down_mean.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    directional_candle_streaks_positive_run:
        1 when true, otherwise 0. runs(close > lag(close)).
    directional_candle_streaks_negative_run:
        1 when true, otherwise 0. -runs(close < lag(close)).
    candle_runs_up_mean:
        Current value of mean(positive_run, length).
    candle_runs_down_mean:
        Current value of mean(negative_run, length).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['directional_candle_streaks_positive_run', 'directional_candle_streaks_negative_run', 'candle_runs_up_mean', 'candle_runs_down_mean']] = bta.directional_candle_streaks(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.directional_candle_streaks(length=11, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("directional_candle_streaks", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(directional_candle_streaks)


if __name__ == "__main__":
    test()
