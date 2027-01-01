"""Relative volume breakout on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.pine_studies._windows import lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def relative_volume_breakout(
    open_: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 50,
    threshold: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare volume with the previous average and require a body larger than two percent for confirmation."""
    positive(length=length)
    bounded(threshold, 0)
    if threshold < 1.5:
        raise ValueError("Expected threshold >= 1.5")
    if any(
        verify_series(s, 1) is None
        for s in (
            open_,
            close,
            volume,
        )
    ):
        return None
    open_ = open_.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    average = mean(volume, length)
    relative = ratio(volume, lag(average))
    mild = (relative >= 1.5) & (relative < threshold)
    strong = relative >= threshold
    confirmed = strong & (ratio(abs(close - open_), open_) > 0.02)
    spike = (volume > 1.8 * average) & (lag(volume) < 1.2 * average)
    table = pd.DataFrame(
        {
            "relative_volume_breakout_relative": relative,
            "relative_volume_breakout_mild": mild.astype(int),
            "relative_volume_breakout_strong": strong.astype(int),
            "relative_volume_breakout_confirmed": confirmed.astype(int),
            "relative_volume_breakout_spike": spike.astype(int),
        },
        index=open_.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


relative_volume_breakout.__doc__ = """
Name:
    Relative Volume Breakout

Description:
    Compare volume with the previous average and require a body larger than two percent
    for confirmation.

Sources:
    Volume Breakout [Afnan] by AfnanTAjuddin, Pine v6, revision 191098 (MPL-2.0).
    https://www.tradingview.com/script/KapcjkeN/

Formula:
    average = mean(volume, length)
    relative = ratio(volume, lag(average))
    mild = (relative >= 1.5) & (relative < threshold)
    strong = relative >= threshold
    confirmed = strong & (ratio(abs(close - open_), open_) > 0.02)
    spike = (volume > 1.8 * average) & (lag(volume) < 1.2 * average)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    relative=50.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Compare volume with the previous average and require a body larger than two percent
    for confirmation.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Positive integer. Default is 50.
    - threshold (float): Nonnegative threshold. Default is 2.0.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns relative_volume_breakout_relative, relative_volume_breakout_mild, relative_volume_breakout_strong, relative_volume_breakout_confirmed, relative_volume_breakout_spike.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    relative_volume_breakout_relative:
        Current value of ratio(volume, lag(average)).
    relative_volume_breakout_mild:
        1 when true, otherwise 0. (relative >= 1.5) & (relative < threshold).
    relative_volume_breakout_strong:
        1 when true, otherwise 0. relative >= threshold.
    relative_volume_breakout_confirmed:
        1 when true, otherwise 0. strong & (ratio(abs(close - open_), open_) >
        0.02).
    relative_volume_breakout_spike:
        1 when true, otherwise 0. (volume > 1.8 * average) & (lag(volume) < 1.2 *
        average).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['relative_volume_breakout_relative', 'relative_volume_breakout_mild', 'relative_volume_breakout_strong', 'relative_volume_breakout_confirmed', 'relative_volume_breakout_spike']] = bta.relative_volume_breakout(df['open'], df['close'], df['volume'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.relative_volume_breakout(length=51, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("relative_volume_breakout", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(relative_volume_breakout)


if __name__ == "__main__":
    test()
