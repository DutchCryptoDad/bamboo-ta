"""Closed-bar Volume Breakout Signals calculation for Expansion 004."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volume_breakout_signals(
    close: pd.Series,
    volume: pd.Series,
    length: int = 20,
    volume_length: int = 50,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Volume Breakout Signals."""
    positive(length=length, volume_length=volume_length)
    if any(
        verify_series(x, 1) is None
        for x in (
            close,
            volume,
        )
    ):
        return None
    close = close.astype(float)
    volume = volume.astype(float)

    # Require volume at least 1.5 times the previous bar and above average. Price relative to
    # its mean determines direction.
    _burst = (volume >= volume.shift() * 1.5) & (volume > mean(volume, volume_length))
    _basis = mean(close, length)
    vbs_buy = (_burst & (close > _basis)).astype(int)
    vbs_sell = (_burst & (close < _basis)).astype(int)
    result = pd.DataFrame(
        {
            "vbs_buy": vbs_buy,
            "vbs_sell": vbs_sell,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volume_breakout_signals.__doc__ = """
Name:
    Volume Breakout Signals

Description:
    Require volume at least 1.5 times the previous bar and above average. Price relative to
    its mean determines direction.
    First non-missing values on the default reference path (one-based): vbs_buy=1, vbs_sell=1.

Sources:
    ceyhun, Pine Script v4, archive 129799, revision 229533 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/rs6zJcxR_Volume%20Breakout%20Trading%20System.pine

Formula:
    Require volume at least 1.5 times the previous bar and above average. Price relative to its mean determines direction.

Availability:
    Leading missing rows on the default reference input: 0
    (vbs_buy, vbs_sell). A zero flag can precede valid inputs. Evaluate signals on closed
    candles.

Interpretation:
    Read vbs_buy, vbs_sell as directional conditions. Check the preceding candle to
    distinguish a new activation from a continuing condition.

Parameters:
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 20.
    - volume_length (int): Volume length in bars. Default is 50.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vbs_buy, vbs_sell.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vbs_buy:
        Calculation in local variables: (_burst & (close > _basis)).astype(int)
    vbs_sell:
        Calculation in local variables: (_burst & (close < _basis)).astype(int)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vbs_buy', 'vbs_sell']] = bta.volume_breakout_signals(df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.volume_breakout_signals(length=23, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.volume_breakout_signals(df['close'], df['volume'])
    feature = result['vbs_buy']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_breakout_signals", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_breakout_signals)


if __name__ == "__main__":
    test()
