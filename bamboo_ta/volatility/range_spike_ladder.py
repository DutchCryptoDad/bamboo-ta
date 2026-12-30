"""Closed-candle Range Spike Ladder calculation."""

import pandas as pd

from bamboo_ta._chart_windows import raw_span
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def range_spike_ladder(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 7,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Return the two highest spike envelopes at three and four times the base period using simple true range without first-bar fallback."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            high,
            low,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    price = (open_ + high + low + close) / 4
    span = raw_span(high, low, close)
    outer = mean(price, length * 4)
    width = 4 * mean(span, length * 4)
    upper = outer + width
    lower = outer - width
    mid = mean(price, length * 3)
    spread = 3.2 * mean(span, length * 3)
    inner_high = mid + spread
    inner_low = mid - spread
    result = pd.DataFrame(
        {
            "rsl_inner_high": inner_high,
            "rsl_inner_low": inner_low,
            "rsl_upper": upper,
            "rsl_lower": lower,
        },
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


range_spike_ladder.__doc__ = """
Name:
    Range Spike Ladder

Description:
    Return the two highest spike envelopes at three and four times the base period using
    simple true range without first-bar fallback.

Sources:
    wnG - Spikes Identifier by wingoutoulouse, Pine v5, revision 4201 (MPL-2.0).
    https://www.tradingview.com/script/iljuhcRZ/

Formula:
    price = (open_ + high + low + close) / 4
    span = raw_span(high, low, close)
    outer = mean(price, length * 4)
    width = 4 * mean(span, length * 4)
    upper = outer + width
    lower = outer - width
    mid = mean(price, length * 3)
    spread = 3.2 * mean(span, length * 3)
    inner_high = mid + spread
    inner_low = mid - spread

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: rsl_inner_high=21, rsl_inner_low=21, rsl_upper=28, rsl_lower=28.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Return the two highest spike envelopes at three and four times the base period using
    simple true range without first-bar fallback. Read the current row before applying any
    shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 7.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rsl_inner_high, rsl_inner_low, rsl_upper, rsl_lower.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    rsl_inner_high:
        Value of inner high on the current candle.
    rsl_inner_low:
        Value of inner low on the current candle.
    rsl_upper:
        Value of upper on the current candle.
    rsl_lower:
        Value of lower on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rsl_inner_high', 'rsl_inner_low', 'rsl_upper', 'rsl_lower']] = bta.range_spike_ladder(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.range_spike_ladder(length=9, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("range_spike_ladder", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(range_spike_ladder)


if __name__ == "__main__":
    test()
