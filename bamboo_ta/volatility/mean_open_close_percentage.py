"""Closed-bar calculation for archive study 123210."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def mean_open_close_percentage(
    open_: pd.Series,
    close: pd.Series,
    length: int = 96,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate mean open close percentage."""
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

    # Signed body percent of close and mean absolute body percent of midpoint.
    oc_percent = 100 * ratio(close - open_, close)
    oc_upper = 200 * mean(ratio(close - open_, close + open_).abs(), length)
    oc_lower = -oc_upper
    result = pd.DataFrame(
        {
            "oc_percent": oc_percent,
            "oc_upper": oc_upper,
            "oc_lower": oc_lower,
        },
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


mean_open_close_percentage.__doc__ = """
Name:
    Mean Open Close Percentage

Description:
    Closed-bar outputs for mOCP - volatility metric.
    First finite candle on the reference path (one-based):
    oc_percent=1, oc_upper=96, oc_lower=96.

Sources:
    cryptonrek, Pine Script v4, archive 123210, revision 221350.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/kogqP5J1_mOCP%20-%20volatility%20metric.pine

Formula:
    Signed body percent of close and mean absolute body percent of midpoint.

Availability:
    Leading missing rows on the default reference input: 0
    (oc_percent); 95 (oc_upper, oc_lower). A zero flag can precede valid inputs. Evaluate
    signals on closed candles.

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 96.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns oc_percent, oc_upper, oc_lower.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    oc_percent:
        Calculation in local variables: 100 * ratio(close - open_, close)
    oc_upper:
        Calculation in local variables: 200 * mean(ratio(close - open_, close + open_).abs(),
        length)
    oc_lower:
        Calculation in local variables: -oc_upper

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['oc_percent', 'oc_upper', 'oc_lower']
    df[columns] = bta.mean_open_close_percentage(df['open'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.mean_open_close_percentage(length=98, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.mean_open_close_percentage(df['open'], df['close'])
    feature = result['oc_percent']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("mean_open_close_percentage", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(mean_open_close_percentage)


if __name__ == "__main__":
    test()
