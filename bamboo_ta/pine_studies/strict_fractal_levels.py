"""Strict fractal levels on closed candles."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import at_event, lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def strict_fractal_levels(
    high: pd.Series,
    low: pd.Series,
    spacing: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Hold the latest strictly rising then falling five-point peak and its mirrored trough. Confirm two spacings after the center."""
    positive(spacing=spacing)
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
    up = (
        (high < lag(high, spacing))
        & (lag(high, spacing) < lag(high, 2 * spacing))
        & (lag(high, 2 * spacing) > lag(high, 3 * spacing))
        & (lag(high, 3 * spacing) > lag(high, 4 * spacing))
    )
    down = (
        (low > lag(low, spacing))
        & (lag(low, spacing) > lag(low, 2 * spacing))
        & (lag(low, 2 * spacing) < lag(low, 3 * spacing))
        & (lag(low, 3 * spacing) < lag(low, 4 * spacing))
    )
    peak = at_event(lag(high, 2 * spacing), up)
    floor = at_event(lag(low, 2 * spacing), down)
    middle = (peak + floor) / 2
    table = pd.DataFrame(
        {
            "strict_fractal_levels_peak": peak,
            "strict_fractal_levels_floor": floor,
            "strict_fractal_levels_middle": middle,
            "strict_fractal_levels_up": up.astype(int),
            "strict_fractal_levels_down": down.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


strict_fractal_levels.__doc__ = """
Name:
    Strict Fractal Levels

Description:
    Hold the latest strictly rising then falling five-point peak and its mirrored
    trough. Confirm two spacings after the center.

Sources:
    [RS]Fractal Levels V1 by RicardoSantos, Pine v5, revision 172125 (MPL-2.0).
    https://www.tradingview.com/script/3zbBUYsg/

Formula:
    up = (high < lag(high, spacing)) & (lag(high, spacing) < lag(high, 2 * spacing)) &
    (lag(high, 2 * spacing) > lag(high, 3 * spacing)) & (lag(high, 3 * spacing) >
    lag(high, 4 * spacing))
    down = (low > lag(low, spacing)) & (lag(low, spacing) > lag(low, 2 * spacing)) &
    (lag(low, 2 * spacing) < lag(low, 3 * spacing)) & (lag(low, 3 * spacing) < lag(low,
    4 * spacing))
    peak = at_event(lag(high, 2 * spacing), up)
    floor = at_event(lag(low, 2 * spacing), down)
    middle = (peak + floor) / 2

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    peak=17, floor=28, middle=28.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Hold the latest strictly rising then falling five-point peak and its mirrored
    trough. Confirm two spacings after the center.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - spacing (int): Spacing in bars. Positive integer. Default is 1.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns strict_fractal_levels_peak, strict_fractal_levels_floor, strict_fractal_levels_middle, strict_fractal_levels_up, strict_fractal_levels_down.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    strict_fractal_levels_peak:
        Current value of at_event(lag(high, 2 * spacing), up).
    strict_fractal_levels_floor:
        Current value of at_event(lag(low, 2 * spacing), down).
    strict_fractal_levels_middle:
        Current value of (peak + floor) / 2.
    strict_fractal_levels_up:
        1 when true, otherwise 0. (high < lag(high, spacing)) & (lag(high, spacing)
        < lag(high, 2 * spacing)) & (lag(high, 2 * spacing) > lag(high, 3 *
        spacing)) & (lag(high, 3 * spacing) > lag(high, 4 * spacing)).
    strict_fractal_levels_down:
        1 when true, otherwise 0. (low > lag(low, spacing)) & (lag(low, spacing) >
        lag(low, 2 * spacing)) & (lag(low, 2 * spacing) < lag(low, 3 * spacing)) &
        (lag(low, 3 * spacing) < lag(low, 4 * spacing)).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['strict_fractal_levels_peak', 'strict_fractal_levels_floor', 'strict_fractal_levels_middle', 'strict_fractal_levels_up', 'strict_fractal_levels_down']] = bta.strict_fractal_levels(df['high'], df['low'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.strict_fractal_levels(spacing=2, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("strict_fractal_levels", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(strict_fractal_levels)


if __name__ == "__main__":
    test()
