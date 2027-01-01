"""Closed-candle Body Swing Oscillator calculation."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def body_swing_oscillator(
    open_: pd.Series,
    close: pd.Series,
    length: int = 7,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Track smoothed signed bodies against a much slower envelope of their absolute amplitude."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    close = close.astype(float)
    value = ema(close - open_, length)
    band = ema(abs(value), 10 * length)
    lower = -band
    upper = band
    result = pd.DataFrame(
        {"bso_value": value, "bso_lower": lower, "bso_upper": upper}, index=open_.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


body_swing_oscillator.__doc__ = """
Name:
    Body Swing Oscillator

Description:
    Track smoothed signed bodies against a much slower envelope of their absolute amplitude.

Sources:
    Swing Oscillator [AstrideUnicorn] by AstrideUnicorn, Pine v5, revision 2680 (MPL-2.0).
    https://www.tradingview.com/script/i4F21wvI/

Formula:
    value = ema(close - open_, length)
    band = ema(abs(value), 10 * length)
    lower = -band
    upper = band

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: bso_value=0, bso_lower=0, bso_upper=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Track smoothed signed bodies against a much slower envelope of their absolute amplitude.
    Read the current row before applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 7.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns bso_value, bso_lower, bso_upper.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    bso_value:
        Value of value on the current candle.
    bso_lower:
        Value of lower on the current candle.
    bso_upper:
        Value of upper on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['bso_value', 'bso_lower', 'bso_upper']] = bta.body_swing_oscillator(df['open'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.body_swing_oscillator(length=9, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("body_swing_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(body_swing_oscillator)


if __name__ == "__main__":
    test()
