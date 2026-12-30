"""Closed-bar calculation for archive study 130014."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import bounded
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def impulse_base(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    threshold: float = 0.5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate impulse base."""
    bounded(threshold, 0, 1)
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

    # Body fraction above or below the threshold with neutral equality and zero range classified
    # as base.
    span = high - low
    body_fraction = ratio((close - open_).abs(), span).mask(span == 0, 0)
    is_base = (span == 0) | (body_fraction < threshold)
    is_impulse = (span > 0) & (body_fraction > threshold)
    result = pd.DataFrame(
        {
            "body_fraction": body_fraction,
            "is_base": is_base.astype(int),
            "is_impulse": is_impulse.astype(int),
        },
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


impulse_base.__doc__ = """
Name:
    Impulse Base

Description:
    Closed-bar outputs for Impulse/Base Identifier.
    First finite candle on the reference path (one-based):
    body_fraction=1.
    Event or state columns: is_base, is_impulse.

Sources:
    jv1239, Pine Script v6, archive 130014, revision 229800.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/s6dgiDjt_Impulse_Base%20Identifier.pine

Formula:
    Body fraction above or below the threshold with neutral equality and zero range classified as base.

Availability:
    Leading missing rows on the default reference input: 0
    (body_fraction, is_base, is_impulse). A zero flag can precede valid inputs. Evaluate
    signals on closed candles.

Interpretation:
    Read body_fraction alongside is_base on the same row. The individual fields are described
    below.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - threshold (float): Trigger level. Default is 0.5.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns body_fraction, is_base, is_impulse.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    body_fraction:
        Calculation in local variables: ratio((close - open_).abs(), span).mask(span == 0, 0)
    is_base:
        One when (span == 0) | (body_fraction < threshold), otherwise zero.
    is_impulse:
        One when (span > 0) & (body_fraction > threshold), otherwise zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['body_fraction', 'is_base', 'is_impulse']
    df[columns] = bta.impulse_base(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.impulse_base(threshold=0.6, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.impulse_base(df['open'], df['high'], df['low'], df['close'])
    feature = result['body_fraction']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("impulse_base", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(impulse_base)


if __name__ == "__main__":
    test()
