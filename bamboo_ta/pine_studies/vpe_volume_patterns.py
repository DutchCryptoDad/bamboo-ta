"""Vpe volume patterns on closed candles."""

import pandas as pd
from numpy import maximum, minimum

from bamboo_ta._pine_windows import bounded
from bamboo_ta.pine_studies._windows import lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def vpe_volume_patterns(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    multiplier: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Require rising volume before accepting doji, hammer or shooting star geometry. Wick ratios compare to the real body."""
    bounded(multiplier, 0)
    if any(
        verify_series(s, 1) is None
        for s in (
            open_,
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    size = high - low
    body = abs(close - open_)
    upper = high - maximum(close, open_)
    lower = minimum(close, open_) - low
    active = volume > lag(volume)
    doji = active & (size > 0) & (body <= size * 0.1)
    solid = active & (body > 0) & (body >= 0.1 * size)
    hammer = (
        solid
        & (lower >= multiplier * body)
        & (upper < body)
        & (maximum(close, open_) > high - 0.33 * size)
    )
    star = (
        solid
        & (upper >= multiplier * body)
        & (lower < body)
        & (minimum(close, open_) < low + 0.33 * size)
    )
    table = pd.DataFrame(
        {
            "vpe_volume_patterns_active": active.astype(int),
            "vpe_volume_patterns_doji": doji.astype(int),
            "vpe_volume_patterns_hammer": hammer.astype(int),
            "vpe_volume_patterns_star": star.astype(int),
        },
        index=open_.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


vpe_volume_patterns.__doc__ = """
Name:
    Vpe Volume Patterns

Description:
    Require rising volume before accepting doji, hammer or shooting star geometry. Wick
    ratios compare to the real body.

Sources:
    VPE Candle Patterns with Volume Confirmation by kschwende, Pine v6, revision 172866 (MPL-2.0).
    https://www.tradingview.com/script/4dgCVLMG/

Formula:
    size = high - low
    body = abs(close - open_)
    upper = high - maximum(close, open_)
    lower = minimum(close, open_) - low
    active = volume > lag(volume)
    doji = active & (size > 0) & (body <= size * 0.1)
    solid = active & (body > 0) & (body >= 0.1 * size)
    hammer = solid & (lower >= multiplier * body) & (upper < body) & (maximum(close,
    open_) > high - 0.33 * size)
    star = solid & (upper >= multiplier * body) & (lower < body) & (minimum(close,
    open_) < low + 0.33 * size)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    Boolean tests start false when required history is absent.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Require rising volume before accepting doji, hammer or shooting star geometry. Wick
    ratios compare to the real body.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - multiplier (float): Nonnegative width or threshold multiplier. Default is 2.0.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vpe_volume_patterns_active, vpe_volume_patterns_doji, vpe_volume_patterns_hammer, vpe_volume_patterns_star.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    vpe_volume_patterns_active:
        1 when true, otherwise 0. volume > lag(volume).
    vpe_volume_patterns_doji:
        1 when true, otherwise 0. active & (size > 0) & (body <= size * 0.1).
    vpe_volume_patterns_hammer:
        1 when true, otherwise 0. solid & (lower >= multiplier * body) & (upper <
        body) & (maximum(close, open_) > high - 0.33 * size).
    vpe_volume_patterns_star:
        1 when true, otherwise 0. solid & (upper >= multiplier * body) & (lower <
        body) & (minimum(close, open_) < low + 0.33 * size).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vpe_volume_patterns_active', 'vpe_volume_patterns_doji', 'vpe_volume_patterns_hammer', 'vpe_volume_patterns_star']] = bta.vpe_volume_patterns(df['open'], df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.vpe_volume_patterns(multiplier=2.2, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("vpe_volume_patterns", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(vpe_volume_patterns)


if __name__ == "__main__":
    test()
