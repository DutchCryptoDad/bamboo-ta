"""Closed-candle Displacement Gap calculation."""

import pandas as pd

from bamboo_ta._chart_windows import choose
from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def displacement_gap(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 100,
    strength: int = 4,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Confirm an unusually large previous body only when the current candle completes a directional gap."""
    positive(length=length, strength=strength)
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
    body = abs(close - open_)
    threshold = deviation(body, length) * strength
    gap = choose(close.shift() > open_.shift(), low > high.shift(2), high < low.shift(2))
    event = (body.shift() > threshold.shift()) & gap
    result = pd.DataFrame(
        {"dgap_threshold": threshold, "dgap_event": event.astype(int)}, index=open_.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


displacement_gap.__doc__ = """
Name:
    Displacement Gap

Description:
    Confirm an unusually large previous body only when the current candle completes a
    directional gap.

Sources:
    Visualizing Displacement [TFO] by tradeforopp, Pine v5, revision 2532 (MPL-2.0).
    https://www.tradingview.com/script/n6djFgQH/

Formula:
    body = abs(close - open_)
    threshold = deviation(body, length) * strength
    gap = choose(close.shift() > open_.shift(), low > high.shift(2), high < low.shift(2))
    event = (body.shift() > threshold.shift()) & gap

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: dgap_threshold=99, dgap_event=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Confirm an unusually large previous body only when the current candle completes a
    directional gap. Read the current row before applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 100.
    - strength (int): Deviation multiplier. Default is 4.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dgap_threshold, dgap_event.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    dgap_threshold:
        Value of threshold on the current candle.
    dgap_event:
        Event flag for event (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['dgap_threshold', 'dgap_event']] = bta.displacement_gap(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.displacement_gap(length=102, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("displacement_gap", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(displacement_gap)


if __name__ == "__main__":
    test()
