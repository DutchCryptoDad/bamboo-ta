"""Vsa volume spread on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_up
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import ema, lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def vsa_volume_spread(
    open_: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 10,
    smooth: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Multiply the difference between smoothed closes and opens by relative one-bar volume, then follow zero crossings of its EMA."""
    positive(length=length)
    positive(smooth=smooth)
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
    spread = (ema(close, length) - ema(open_, length)) * ratio(volume, lag(volume))
    trend = ema(spread, smooth)
    bull = cross_up(trend)
    bear = cross_up(-trend)
    table = pd.DataFrame(
        {
            "vsa_volume_spread_spread": spread,
            "vsa_volume_spread_trend": trend,
            "vsa_volume_spread_bull": bull.astype(int),
            "vsa_volume_spread_bear": bear.astype(int),
        },
        index=open_.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


vsa_volume_spread.__doc__ = """
Name:
    Vsa Volume Spread

Description:
    Multiply the difference between smoothed closes and opens by relative one-bar
    volume, then follow zero crossings of its EMA.

Sources:
    VSA Volume Spread Analysis by traderharikrishna, Pine v5, revision 177719 (MPL-2.0).
    https://www.tradingview.com/script/8uUyDG0j/

Formula:
    spread = (ema(close, length) - ema(open_, length)) * ratio(volume, lag(volume))
    trend = ema(spread, smooth)
    bull = cross_up(trend)
    bear = cross_up(-trend)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    spread=1, trend=1.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Multiply the difference between smoothed closes and opens by relative one-bar
    volume, then follow zero crossings of its EMA.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Positive integer. Default is 10.
    - smooth (int): Smooth in bars. Positive integer. Default is 20.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vsa_volume_spread_spread, vsa_volume_spread_trend, vsa_volume_spread_bull, vsa_volume_spread_bear.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    vsa_volume_spread_spread:
        Current value of (ema(close, length) - ema(open_, length)) * ratio(volume,
        lag(volume)).
    vsa_volume_spread_trend:
        Current value of ema(spread, smooth).
    vsa_volume_spread_bull:
        1 when true, otherwise 0. cross_up(trend).
    vsa_volume_spread_bear:
        1 when true, otherwise 0. cross_up(-trend).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vsa_volume_spread_spread', 'vsa_volume_spread_trend', 'vsa_volume_spread_bull', 'vsa_volume_spread_bear']] = bta.vsa_volume_spread(df['open'], df['close'], df['volume'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.vsa_volume_spread(length=11, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("vsa_volume_spread", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(vsa_volume_spread)


if __name__ == "__main__":
    test()
