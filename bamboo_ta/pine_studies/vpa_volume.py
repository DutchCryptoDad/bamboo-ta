"""Vpa volume on closed candles."""

import pandas as pd

from bamboo_ta._chart_windows import choose
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio, weighted
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import lag, linear, rounded
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def vpa_volume(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 60,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare volume to its mean and filter signed price pressure by the long regression slope."""
    positive(length=length)
    if any(
        verify_series(s, 1) is None
        for s in (
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    baseline = mean(volume, length)
    smooth = mean(close, 5)
    slope = (linear(smooth, 40) - linear(lag(close, 3), 40)) / 3
    location = rounded(
        choose(close == low, weighted(high - close, 30), ratio(high - low, close - low)), 9
    )
    up = close > lag(close)
    down = close < lag(close)
    bull = (
        up & (location < 2) & (low > lag(low))
        | up & (volume > lag(volume))
        | down & (volume < lag(volume))
    ) & (slope > 0)
    bear = (
        down & (location > 2)
        | down & (volume > lag(volume))
        | up & (location < 2) & (low < lag(low))
        | up & (location > 2)
    ) & (slope < 0)
    table = pd.DataFrame(
        {
            "vpa_volume_baseline": baseline,
            "vpa_volume_slope": slope,
            "vpa_volume_bull": bull.astype(int),
            "vpa_volume_bear": bear.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


vpa_volume.__doc__ = """
Name:
    Vpa Volume

Description:
    Compare volume to its mean and filter signed price pressure by the long regression
    slope.

Sources:
    VPA Volume by karthikmarar, Pine v4, revision 196088 (MPL-2.0).
    https://www.tradingview.com/script/Onr8Ctbv/

Formula:
    baseline = mean(volume, length)
    smooth = mean(close, 5)
    slope = (linear(smooth, 40) - linear(lag(close, 3), 40)) / 3
    location = rounded(choose(close == low, weighted(high - close, 30), ratio(high -
    low, close - low)), 9)
    up = close > lag(close)
    down = close < lag(close)
    bull = (up & (location < 2) & (low > lag(low)) | up & (volume > lag(volume)) | down
    & (volume < lag(volume))) & (slope > 0)
    bear = (down & (location > 2) | down & (volume > lag(volume)) | up & (location < 2)
    & (low < lag(low)) | up & (location > 2)) & (slope < 0)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    baseline=59, slope=43.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Compare volume to its mean and filter signed price pressure by the long regression
    slope.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Positive integer. Default is 60.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vpa_volume_baseline, vpa_volume_slope, vpa_volume_bull, vpa_volume_bear.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    vpa_volume_baseline:
        Current value of mean(volume, length).
    vpa_volume_slope:
        Current value of (linear(smooth, 40) - linear(lag(close, 3), 40)) / 3.
    vpa_volume_bull:
        1 when true, otherwise 0. (up & (location < 2) & (low > lag(low)) | up &
        (volume > lag(volume)) | down & (volume < lag(volume))) & (slope > 0).
    vpa_volume_bear:
        1 when true, otherwise 0. (down & (location > 2) | down & (volume >
        lag(volume)) | up & (location < 2) & (low < lag(low)) | up & (location > 2))
        & (slope < 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vpa_volume_baseline', 'vpa_volume_slope', 'vpa_volume_bull', 'vpa_volume_bear']] = bta.vpa_volume(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.vpa_volume(length=61, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("vpa_volume", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(vpa_volume)


if __name__ == "__main__":
    test()
