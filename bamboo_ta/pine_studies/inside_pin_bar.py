"""Inside pin bar on closed candles."""

import pandas as pd
from numpy import maximum, minimum

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.pine_studies._windows import lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def inside_pin_bar(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 2,
    multiplier: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare the candle with the previous two-bar envelope and require a long wick and compact body for a pin bar."""
    positive(length=length)
    bounded(multiplier, 0)
    if any(
        verify_series(s, 1) is None
        for s in (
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
    # Resolve trailing windows before shifting or filling the finished table.
    inside = (high < lag(highest(high, length))) & (low > lag(lowest(low, length)))
    body = abs(close - open_)
    wick = maximum(high - maximum(close, open_), minimum(close, open_) - low)
    pin = (wick > body * multiplier) & (body < 0.3 * (high - low))
    both = inside & pin
    table = pd.DataFrame(
        {
            "inside_pin_bar_inside": inside.astype(int),
            "inside_pin_bar_pin": pin.astype(int),
            "inside_pin_bar_both": both.astype(int),
        },
        index=open_.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


inside_pin_bar.__doc__ = """
Name:
    Inside Pin Bar

Description:
    Compare the candle with the previous two-bar envelope and require a long wick and
    compact body for a pin bar.

Sources:
    EagleVision.V33 - Inside Pin Bar by AR33_, Pine v5, revision 169887 (MPL-2.0).
    https://www.tradingview.com/script/24HtaQRg/

Formula:
    inside = (high < lag(highest(high, length))) & (low > lag(lowest(low, length)))
    body = abs(close - open_)
    wick = maximum(high - maximum(close, open_), minimum(close, open_) - low)
    pin = (wick > body * multiplier) & (body < 0.3 * (high - low))
    both = inside & pin

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    Boolean tests start false when required history is absent.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Compare the candle with the previous two-bar envelope and require a long wick and
    compact body for a pin bar.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 2.
    - multiplier (float): Nonnegative width or threshold multiplier. Default is 2.0.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns inside_pin_bar_inside, inside_pin_bar_pin, inside_pin_bar_both.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    inside_pin_bar_inside:
        1 when true, otherwise 0. (high < lag(highest(high, length))) & (low >
        lag(lowest(low, length))).
    inside_pin_bar_pin:
        1 when true, otherwise 0. (wick > body * multiplier) & (body < 0.3 * (high -
        low)).
    inside_pin_bar_both:
        1 when true, otherwise 0. inside & pin.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['inside_pin_bar_inside', 'inside_pin_bar_pin', 'inside_pin_bar_both']] = bta.inside_pin_bar(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.inside_pin_bar(length=3, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("inside_pin_bar", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(inside_pin_bar)


if __name__ == "__main__":
    test()
