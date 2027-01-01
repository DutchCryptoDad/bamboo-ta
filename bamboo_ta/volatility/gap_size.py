"""Independent calculation for archive study 5335."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import bounded
from bamboo_ta.utils import finalize_dataframe, get_offset, safe_round, verify_series


def gap_size(
    open_: pd.Series,
    close: pd.Series,
    percent: bool = True,
    threshold: float = 1.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate gap size at candle close."""
    if not isinstance(percent, (bool, np.bool_)):
        raise ValueError("percent must be boolean")
    bounded(threshold, 0.001, 100)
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

    # Measure the opening gap against the previous close in price units or as a percentage of
    # the current open.
    gap_value = open_ - close.shift()
    if percent:
        gap_value = 100 * (1 - ratio(close.shift(), open_))
    # Pine compares rounded operands but plots the original floating-point gap.
    gap_trigger = safe_round(gap_value.abs()) >= safe_round(float(threshold))
    gap_up = gap_trigger & (gap_value > 0)
    gap_down = gap_trigger & (gap_value < 0)
    result = pd.DataFrame(
        {
            "gap_value": gap_value,
            "gap_trigger": gap_trigger.astype(int),
            "gap_up": gap_up.astype(int),
            "gap_down": gap_down.astype(int),
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


gap_size.__doc__ = """
Name:
    GSI (Gap Size Indicator)

Description:
    The absolute gap triggers at or above the threshold. Compare the signed value
    for direction. Only the comparison rounds both operands to nine decimals.
    Earliest meaningful default value or event on a dense series: candle 2.

Sources:
    noop-noop, Pine Script v5, archive 5335, revision 5353.
    https://www.tradingview.com/script/dtSdvM0J-GSI-Gap-Size-Indicator/

Formula:
    Measure the opening gap against the previous close in price units or as a
    percentage of the current open.

Availability:
    Leading missing rows on the default reference input: 1
    (gap_value); 0 (gap_trigger, gap_up, gap_down). A zero flag can precede valid inputs.
    Evaluate signals on closed candles.

Interpretation:
    Read gap_value alongside gap_trigger on the same row. The individual fields are described
    below.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - percent (bool): Use percentage units. Default is True.
    - threshold (float): Absolute trigger in selected units. Default is 1.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns gap_value, gap_trigger, gap_up, gap_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    gap_value:
        gap value (GSI (Gap Size Indicator)). Access this field with result['gap_value'].
    gap_trigger:
        One when safe_round(gap_value.abs()) >= safe_round(float(threshold)), otherwise zero.
    gap_up:
        One when gap_trigger & (gap_value > 0), otherwise zero.
    gap_down:
        One when gap_trigger & (gap_value < 0), otherwise zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['gap_value', 'gap_trigger', 'gap_up', 'gap_down']
    df[columns] = bta.gap_size(df['open'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.gap_size(percent=False, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.gap_size(df['open'], df['close'])
    feature = result['gap_value']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("gap_size", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(gap_size)


if __name__ == "__main__":
    test()
