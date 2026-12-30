"""Closed-bar calculation for archive study 116388."""

import pandas as pd

from bamboo_ta._pine_series import pivot
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def icc_market_structure(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    left: int = 2,
    right: int = 2,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate icc market structure."""
    positive(left=left, right=right)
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

    # Confirmed swing breaks, failed sweeps, three-bar gaps and opposing prior candles at
    # breaks.
    top = pivot(high, left, right).ffill()
    bottom = -pivot(-low, left, right).ffill()
    icc_bos_up = close > top
    icc_bos_down = close < bottom
    icc_sweep_high = (high > top) & (close < top)
    icc_sweep_low = (low < bottom) & (close > bottom)
    icc_gap_up = low > high.shift(2)
    icc_gap_down = high < low.shift(2)
    icc_block_up = icc_bos_up & (close.shift() < open_.shift())
    icc_block_down = icc_bos_down & (close.shift() > open_.shift())
    result = pd.DataFrame(
        {
            "icc_bos_up": icc_bos_up.astype(int),
            "icc_bos_down": icc_bos_down.astype(int),
            "icc_sweep_high": icc_sweep_high.astype(int),
            "icc_sweep_low": icc_sweep_low.astype(int),
            "icc_gap_up": icc_gap_up.astype(int),
            "icc_gap_down": icc_gap_down.astype(int),
            "icc_block_up": icc_block_up.astype(int),
            "icc_block_down": icc_block_down.astype(int),
        },
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


icc_market_structure.__doc__ = """
Name:
    Icc Market Structure

Description:
    Closed-bar outputs for ICC + Fractals + OB + FVG (Smart Money Lite).
    Event or state columns: icc_bos_up, icc_bos_down, icc_sweep_high, icc_sweep_low, icc_gap_up, icc_gap_down, icc_block_up, icc_block_down.

Sources:
    eman4ever53, Pine Script v6, archive 116388, revision 212799.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/dInRUlNN_ICC%20%2B%20Fractals%20%2B%20OB%20%2B%20FVG%20%28Smart%20Money%20Lite%29.pine

Formula:
    Confirmed swing breaks, failed sweeps, three-bar gaps and opposing prior candles at breaks.

Availability:
    Leading missing rows on the default reference input: 0
    (icc_bos_up, icc_bos_down, icc_sweep_high, icc_sweep_low, icc_gap_up, icc_gap_down,
    icc_block_up, icc_block_down). A zero flag can precede valid inputs. Evaluate signals on
    closed candles.

Interpretation:
    Read icc_bos_up alongside icc_bos_down on the same row. The individual fields are
    described below.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - left (int): Left in bars. Default is 2.
    - right (int): Right in bars. Default is 2.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns icc_bos_up, icc_bos_down, icc_sweep_high, icc_sweep_low, icc_gap_up, icc_gap_down, icc_block_up, icc_block_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    icc_bos_up:
        One when close > top, otherwise zero.
    icc_bos_down:
        One when close < bottom, otherwise zero.
    icc_sweep_high:
        One when (high > top) & (close < top), otherwise zero.
    icc_sweep_low:
        One when (low < bottom) & (close > bottom), otherwise zero.
    icc_gap_up:
        One when low > high.shift(2), otherwise zero.
    icc_gap_down:
        One when high < low.shift(2), otherwise zero.
    icc_block_up:
        One when icc_bos_up & (close.shift() < open_.shift()), otherwise zero.
    icc_block_down:
        One when icc_bos_down & (close.shift() > open_.shift()), otherwise zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['icc_bos_up', 'icc_bos_down', 'icc_sweep_high', 'icc_sweep_low', 'icc_gap_up', 'icc_gap_down', 'icc_block_up', 'icc_block_down']
    df[columns] = bta.icc_market_structure(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.icc_market_structure(left=4, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.icc_market_structure(df['open'], df['high'], df['low'], df['close'])
    feature = result['icc_bos_up']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("icc_market_structure", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(icc_market_structure)


if __name__ == "__main__":
    test()
