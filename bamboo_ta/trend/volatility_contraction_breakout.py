"""Closed-bar calculation for archive study 22723."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_series import cross_up, highest, lowest, mean
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volatility_contraction_breakout(
    open_: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 5,
    volume_length: int = 5,
    threshold: float = 10.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate volatility contraction breakout."""
    positive(length=length, volume_length=volume_length)
    bounded(threshold, 0)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            close,
            volume,
        )
    ):
        return None
    open_ = open_.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)

    # Body-only width percent crossing the threshold with above-average volume.
    top = highest(np.maximum(close, open_), length)
    bottom = lowest(np.minimum(close, open_), length)
    body_range_pct = 100 * ratio(top - bottom, bottom)
    body_breakout = (volume > mean(volume, volume_length)) & cross_up(body_range_pct - threshold)
    result = pd.DataFrame(
        {
            "body_range_pct": body_range_pct,
            "body_breakout": body_breakout.astype(int),
        },
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volatility_contraction_breakout.__doc__ = """
Name:
    Volatility Contraction Breakout

Description:
    Closed-bar outputs for Volatility Contraction.
    First finite candle on the reference path (one-based):
    body_range_pct=1.
    Event or state columns: body_breakout.

Sources:
    NDO-42, Pine Script v5, archive 22723, revision 174141.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/5luiAIZm_Volatility%20Contraction.pine

Formula:
    Body-only width percent crossing the threshold with above-average volume.

Availability:
    Leading missing rows on the default reference input: 0
    (body_range_pct, body_breakout). A zero flag can precede valid inputs. Evaluate signals on
    closed candles.

Interpretation:
    Read body_range_pct alongside body_breakout on the same row. The individual fields are
    described below.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 5.
    - volume_length (int): Volume length in bars. Default is 5.
    - threshold (float): Trigger level. Default is 10.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns body_range_pct, body_breakout.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    body_range_pct:
        Calculation in local variables: 100 * ratio(top - bottom, bottom)
    body_breakout:
        One when (volume > mean(volume, volume_length)) & cross_up(body_range_pct - threshold),
        otherwise zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['body_range_pct', 'body_breakout']
    df[columns] = bta.volatility_contraction_breakout(df['open'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.volatility_contraction_breakout(length=7, threshold=3, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.volatility_contraction_breakout(df['open'], df['close'], df['volume'])
    feature = result['body_range_pct']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volatility_contraction_breakout", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volatility_contraction_breakout)


if __name__ == "__main__":
    test()
