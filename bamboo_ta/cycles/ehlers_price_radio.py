"""Closed-candle Ehlers Price Radio calculations."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest, mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def ehlers_price_radio(
    close: pd.Series,
    length: int = 14,
    delay: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Separate the envelope of price changes from their clipped frequency component."""
    positive(length=length)
    positive(delay=delay)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    x = close.diff(delay)
    amp = mean(highest(x.abs(), 4), length)
    fm = mean((10 * x).clip(lower=lowest(x, length), upper=highest(x, length)), length)
    values = x, amp, -amp, fm
    result = pd.DataFrame(
        dict(zip(["epr_change", "epr_upper", "epr_lower", "epr_fm"], values, strict=True)),
        index=close.index,
    )
    for label in []:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


ehlers_price_radio.__doc__ = """
Name:
    Ehlers Price Radio

Description:
    Separate the envelope of price changes from their clipped frequency component.

Sources:
    John Ehlers - The Price Radio by RicardoSantos, Pine v4, revision 204472 (MPL-2.0).
    https://www.tradingview.com/script/W5lBL0MV-John-Ehlers-The-Price-Radio/

Formula:
    Use the lagged close difference. Average its maximum absolute change over four bars for
    AM. For FM clamp ten times the change to its trailing range before averaging. Extrema use
    available history and averages need length valid observations.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Raw price change. Compare consecutive valid observations.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - length (int): Main lookback in bars. Default is 14.
    - delay (int): Delay period. Default is 1.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns epr_change, epr_upper, epr_lower, epr_fm. Empty input returns None.
    A prefix adds prefix_ before each column.

Column meaning + practical usage:
    epr_change:
        Raw price change.
    epr_upper:
        Amplitude envelope.
    epr_lower:
        Negative envelope.
    epr_fm:
        Smoothed clipped change.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['epr_change', 'epr_upper', 'epr_lower', 'epr_fm']] = bta.ehlers_price_radio(df['close'])

    # Method 2: Inspect one output
    result = bta.ehlers_price_radio(df['close'])
    feature = result['epr_change']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.ehlers_price_radio(length=16, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("ehlers_price_radio", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(ehlers_price_radio)


if __name__ == "__main__":
    test()
