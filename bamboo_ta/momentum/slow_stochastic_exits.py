"""Closed-bar Slow Stochastic Exits calculation."""

import pandas as pd
from bamboo_ta._pine_series import mean, location, cross_up, cross_down
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def slow_stochastic_exits(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 9,
    smooth: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Slow Stochastic Exits."""
    positive(length=length, smooth=smooth)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Smooth range position twice with equal simple windows. Detect upward 20 and downward 80
    # crossings on the final line.
    raw_k = 100 * location(close, high, low, length)
    smoothed_d = mean(raw_k, smooth)
    slow_line = mean(smoothed_d, smooth)
    values = (raw_k, smoothed_d, slow_line, cross_up(slow_line - 20), cross_down(slow_line - 80))
    result = pd.DataFrame(
        dict(zip(["sse_k", "sse_d", "sse_slow", "sse_up", "sse_down"], values, strict=True)),
        index=high.index,
    )
    for column in ["sse_up", "sse_down"]:
        result[column] = result[column].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


slow_stochastic_exits.__doc__ = """
Name:
    Slow Stochastic Exits

Description:
    Smooth range position twice with equal simple windows. Detect upward 20 and downward 80
    crossings on the final line.
    First non-missing values on the default reference path (one-based): sse_k=1, sse_d=3, sse_slow=5, sse_up=1, sse_down=1.

Sources:
    kaneda_cocoroto_co, Pine Script v5, archive 33454, revision 62780 (MPL-2.0).
    https://github.com/koji-mizumoto/Pine-Script-Trial/blob/ff6b664719ac0a47850410b1723d1c5888a1bc03/kaneda/stochastic.pine

Formula:
    Smooth range position twice with equal simple windows. Detect upward 20 and downward 80 crossings on the final line.

Availability:
    Leading missing rows on the default reference input: 0
    (sse_k, sse_up, sse_down); 2 (sse_d); 4 (sse_slow). A zero flag can precede valid inputs.
    Evaluate signals on closed candles.

Interpretation:
    K measures range position. D smooths K once and slow smooths it again. Up requires slow to
    cross above 20, down requires it to cross below 80.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 9.
    - smooth (int): Smooth in bars. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns sse_k, sse_d, sse_slow, sse_up, sse_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    sse_k:
        Calculation in local variables: 100 * location(close, high, low, length)
    sse_d:
        Calculation in local variables: mean(raw_k, smooth)
    sse_slow:
        Calculation in local variables: mean(smoothed_d, smooth)
    sse_up:
        Calculation in local variables: cross_up(slow_line - 20)
    sse_down:
        Calculation in local variables: cross_down(slow_line - 80)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['sse_k', 'sse_d', 'sse_slow', 'sse_up', 'sse_down']] = bta.slow_stochastic_exits(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.slow_stochastic_exits(length=11, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.slow_stochastic_exits(df['high'], df['low'], df['close'])
    feature = result['sse_k']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("slow_stochastic_exits", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(slow_stochastic_exits)


if __name__ == "__main__":
    test()
