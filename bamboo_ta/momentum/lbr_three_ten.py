"""Closed-bar calculation for archive study 135141."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def lbr_three_ten(
    close: pd.Series,
    length: int = 16,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate lbr three ten."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # Three minus ten bar simple average with a trailing signal average.
    lbr_spread = mean(close, 3) - mean(close, 10)
    lbr_trend = mean(lbr_spread, length)
    result = pd.DataFrame(
        {
            "lbr_spread": lbr_spread,
            "lbr_trend": lbr_trend,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


lbr_three_ten.__doc__ = """
Name:
    Lbr Three Ten

Description:
    Closed-bar outputs for ka66: LBR-3-10.
    First finite candle on the reference path (one-based):
    lbr_spread=10, lbr_trend=25.

Sources:
    ka66, Pine Script v4, archive 135141, revision 236273.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/xql9c4F7_ka66_%20LBR-3-10.pine

Formula:
    Three minus ten bar simple average with a trailing signal average.

Availability:
    Leading missing rows on the default reference input: 9
    (lbr_spread); 24 (lbr_trend). A zero flag can precede valid inputs. Evaluate signals on
    closed candles.

Interpretation:
    Read lbr_spread alongside lbr_trend on the same row. The individual fields are described
    below.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 16.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns lbr_spread, lbr_trend.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    lbr_spread:
        Calculation in local variables: mean(close, 3) - mean(close, 10)
    lbr_trend:
        Calculation in local variables: mean(lbr_spread, length)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['lbr_spread', 'lbr_trend']
    df[columns] = bta.lbr_three_ten(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.lbr_three_ten(length=18, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.lbr_three_ten(df['close'])
    feature = result['lbr_spread']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("lbr_three_ten", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(lbr_three_ten)


if __name__ == "__main__":
    test()
