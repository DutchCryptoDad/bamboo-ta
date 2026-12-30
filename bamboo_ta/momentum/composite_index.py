"""Independent calculation for archive study 35057."""

import pandas as pd

from bamboo_ta._pine_stats import rsi
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def composite_index(
    close: pd.Series,
    rsi_length: int = 14,
    momentum_length: int = 9,
    smooth: int = 3,
    fast: int = 13,
    slow: int = 33,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate composite index at candle close."""
    positive(
        rsi_length=rsi_length, momentum_length=momentum_length, smooth=smooth, fast=fast, slow=slow
    )
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # Add the lagged change in Wilder RSI to its simple average. Cross the resulting index
    # against its slow average.
    value = rsi(close, rsi_length)
    composite = value.diff(momentum_length) + value.rolling(smooth).mean()
    composite_fast = composite.rolling(fast).mean()
    composite_slow = composite.rolling(slow).mean()
    spread = composite - composite_slow
    composite_up = (spread > 0) & (spread.shift() <= 0)
    composite_down = (spread < 0) & (spread.shift() >= 0)
    result = pd.DataFrame(
        {
            "composite": composite,
            "composite_fast": composite_fast,
            "composite_slow": composite_slow,
            "composite_up": composite_up.astype(int),
            "composite_down": composite_down.astype(int),
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


composite_index.__doc__ = """
Name:
    Composite Index [Auto Signals]

Description:
    The source fixes the two signal windows at 13 and 33. Crossings need a prior
    pair.
    Earliest meaningful default value or event on a dense series: candle 24.

Sources:
    liaor, Pine Script v6, archive 35057, revision 66006.
    https://github.com/regalouisei/collect-tradingview/blob/246585fa868efd79b3c8b8d56a9b7b5e19851742/pinescript/oscillators/composite-index-auto-signals.pine

Formula:
    Add the lagged change in Wilder RSI to its simple average. Cross the resulting
    index against its slow average.

Availability:
    Leading missing rows on the default reference input: 23
    (composite); 35 (composite_fast); 55 (composite_slow); 0 (composite_up, composite_down). A
    zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Read composite alongside composite_fast on the same row. The individual fields are
    described below.

Parameters:
    - close (pd.Series): Candle close values.
    - rsi_length (int): Wilder RSI period. Default is 14.
    - momentum_length (int): RSI difference lag. Default is 9.
    - smooth (int): Smoothing window. Default is 3.
    - fast (int): Short window. Default is 13.
    - slow (int): Long window. Default is 33.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns composite, composite_fast, composite_slow, composite_up, composite_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    composite:
        Calculation in local variables: value.diff(momentum_length) + value.rolling(smooth).mean()
    composite_fast:
        Calculation in local variables: composite.rolling(fast).mean()
    composite_slow:
        Calculation in local variables: composite.rolling(slow).mean()
    composite_up:
        One when (spread > 0) & (spread.shift() <= 0), otherwise zero.
    composite_down:
        One when (spread < 0) & (spread.shift() >= 0), otherwise zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['composite', 'composite_fast', 'composite_slow', 'composite_up', 'composite_down']
    df[columns] = bta.composite_index(df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.composite_index(rsi_length=8, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.composite_index(df['close'])
    feature = result['composite']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("composite_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(composite_index)


if __name__ == "__main__":
    test()
