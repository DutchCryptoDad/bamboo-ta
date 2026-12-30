"""Closed-bar Hg Standard Deviation calculation for Expansion 004."""

import pandas as pd

from bamboo_ta._pine_series import highest
from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def hg_standard_deviation(
    close: pd.Series,
    length: int = 20,
    lookback: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Hg Standard Deviation."""
    positive(length=length, lookback=lookback)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # Track population deviation and its recent maximum.
    hg_deviation = deviation(close, length)
    hg_threshold = highest(hg_deviation, lookback)
    result = pd.DataFrame(
        {
            "hg_deviation": hg_deviation,
            "hg_threshold": hg_threshold,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


hg_standard_deviation.__doc__ = """
Name:
    Hg Standard Deviation

Description:
    Track population deviation and its recent maximum.
    First non-missing values on the default reference path (one-based): hg_deviation=20, hg_threshold=20.

Sources:
    hgorkem, Pine Script v6, archive 110599, revision 205568 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/X16Y8BN2_HG%20StdDev.pine

Formula:
    Track population deviation and its recent maximum.

Availability:
    Leading missing rows on the default reference input: 19
    (hg_deviation, hg_threshold). A zero flag can precede valid inputs. Evaluate signals on
    closed candles.

Interpretation:
    Read hg_deviation alongside hg_threshold on the same row. The individual fields are
    described below.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - lookback (int): Lookback in bars. Default is 10.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hg_deviation, hg_threshold.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    hg_deviation:
        Calculation in local variables: deviation(close, length)
    hg_threshold:
        Calculation in local variables: highest(hg_deviation, lookback)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['hg_deviation', 'hg_threshold']] = bta.hg_standard_deviation(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.hg_standard_deviation(length=23, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.hg_standard_deviation(df['close'])
    feature = result['hg_deviation']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("hg_standard_deviation", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(hg_standard_deviation)


if __name__ == "__main__":
    test()
