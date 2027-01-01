"""Fractal extension anchors on closed candles."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import is_pivot, top_level
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def fractal_extension_anchors(
    high: pd.Series,
    low: pd.Series,
    depth: int = 9,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Expose the latest confirmed pivot high and low as extension anchors. Excludes rendered sequence objects and projected lines."""
    positive(depth=depth)
    if any(
        verify_series(s, 1) is None
        for s in (
            high,
            low,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    peak = top_level(high, depth)
    floor = -top_level(-low, depth)
    upper = is_pivot(high, depth)
    lower = is_pivot(-low, depth)
    table = pd.DataFrame(
        {
            "fractal_extension_anchors_peak": peak,
            "fractal_extension_anchors_floor": floor,
            "fractal_extension_anchors_upper": upper.astype(int),
            "fractal_extension_anchors_lower": lower.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


fractal_extension_anchors.__doc__ = """
Name:
    Fractal Extension Anchors

Description:
    Expose the latest confirmed pivot high and low as extension anchors. Excludes
    rendered sequence objects and projected lines.

Sources:
    FibExtender [tradeviZion] by TradeVizion, Pine v6, revision 188090 (MPL-2.0).
    https://www.tradingview.com/script/HvkghHmA/

Formula:
    peak = top_level(high, depth)
    floor = -top_level(-low, depth)
    upper = is_pivot(high, depth)
    lower = is_pivot(-low, depth)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    peak=18, floor=67.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Expose the latest confirmed pivot high and low as extension anchors. Excludes
    rendered sequence objects and projected lines.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - depth (int): Depth in bars. Positive integer. Default is 9.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns fractal_extension_anchors_peak, fractal_extension_anchors_floor, fractal_extension_anchors_upper, fractal_extension_anchors_lower.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    fractal_extension_anchors_peak:
        Current value of top_level(high, depth).
    fractal_extension_anchors_floor:
        Current value of -top_level(-low, depth).
    fractal_extension_anchors_upper:
        1 when true, otherwise 0. is_pivot(high, depth).
    fractal_extension_anchors_lower:
        1 when true, otherwise 0. is_pivot(-low, depth).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['fractal_extension_anchors_peak', 'fractal_extension_anchors_floor', 'fractal_extension_anchors_upper', 'fractal_extension_anchors_lower']] = bta.fractal_extension_anchors(df['high'], df['low'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.fractal_extension_anchors(depth=10, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("fractal_extension_anchors", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(fractal_extension_anchors)


if __name__ == "__main__":
    test()
