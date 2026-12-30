"""Closed-candle Fractal Leg Ratios calculation."""

import pandas as pd

from bamboo_ta._chart_windows import choose, occurrence, turn
from bamboo_ta._pine_series import since
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def fractal_leg_ratios(
    high: pd.Series,
    low: pd.Series,
    stride: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Measure XABCD leg ratios at alternating strict five-point turns. Wait two strides for confirmation and never backdate."""
    positive(stride=stride)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    top = turn(high, stride)
    bottom = turn(-low, stride)
    age = (since(top) - since(bottom)).shift()
    event = top & (age > 0) | bottom & (age < 0)
    point = choose(top & (age > 0), high.shift(2 * stride), low.shift(2 * stride))
    start = occurrence(event, point, 4)
    one = occurrence(event, point, 3)
    two = occurrence(event, point, 2)
    three = occurrence(event, point, 1)
    end = occurrence(event, point, 0)
    xab = abs(ratio(two - one, start - one))
    xad = abs(ratio(one - end, start - one))
    abc = abs(ratio(two - three, one - two))
    bcd = abs(ratio(three - end, two - three))
    result = pd.DataFrame(
        {"flr_xab": xab, "flr_xad": xad, "flr_abc": abc, "flr_bcd": bcd}, index=high.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


fractal_leg_ratios.__doc__ = """
Name:
    Fractal Leg Ratios

Description:
    Measure XABCD leg ratios at alternating strict five-point turns. Wait two strides for
    confirmation and never backdate.

Sources:
    Fractal Pattern Recognition (XABCD) by RicardoSantos, Pine v5, revision 227811 (MPL-2.0).
    https://www.tradingview.com/script/qP1sumcX/

Formula:
    top = turn(high, stride)
    bottom = turn(-low, stride)
    age = (since(top) - since(bottom)).shift()
    event = top & (age > 0) | bottom & (age < 0)
    point = choose(top & (age > 0), high.shift(2 * stride), low.shift(2 * stride))
    start = occurrence(event, point, 4)
    one = occurrence(event, point, 3)
    two = occurrence(event, point, 2)
    three = occurrence(event, point, 1)
    end = occurrence(event, point, 0)
    xab = abs(ratio(two - one, start - one))
    xad = abs(ratio(one - end, start - one))
    abc = abs(ratio(two - three, one - two))
    bcd = abs(ratio(three - end, two - three))

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: flr_xab=168, flr_xad=168, flr_abc=120, flr_bcd=105.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Measure XABCD leg ratios at alternating strict five-point turns. Read the current row
    before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - stride (int): Stride in bars. Default is 1.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns flr_xab, flr_xad, flr_abc, flr_bcd.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    flr_xab:
        Value of xab on the current candle.
    flr_xad:
        Value of xad on the current candle.
    flr_abc:
        Value of abc on the current candle.
    flr_bcd:
        Value of bcd on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['flr_xab', 'flr_xad', 'flr_abc', 'flr_bcd']] = bta.fractal_leg_ratios(df['high'], df['low'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.fractal_leg_ratios(stride=2, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("fractal_leg_ratios", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(fractal_leg_ratios)


if __name__ == "__main__":
    test()
