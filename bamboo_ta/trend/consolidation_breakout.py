"""Closed-bar calculation for archive study 22718."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest, since
from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def consolidation_breakout(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 10,
    min_bars: int = 8,
    atr_length: int = 14,
    multiplier: float = 2.7,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate consolidation breakout."""
    positive(length=length, min_bars=min_bars, atr_length=atr_length)
    bounded(multiplier, 0)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)

    # Sustained narrow range relative to ATR followed by a close outside the prior zone.
    cons_high = highest(high, length)
    cons_low = lowest(low, length)
    limit = chart_atr(high, low, close, atr_length) * multiplier
    consolidating = since(~(cons_high - cons_low < limit)) >= min_bars
    ended = consolidating.shift(fill_value=False) & ~consolidating
    cons_long = ended & (close > cons_high.shift())
    cons_short = ended & (close < cons_low.shift())
    result = pd.DataFrame(
        {
            "cons_high": cons_high,
            "cons_low": cons_low,
            "consolidating": consolidating.astype(int),
            "cons_long": cons_long.astype(int),
            "cons_short": cons_short.astype(int),
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


consolidation_breakout.__doc__ = """
Name:
    Consolidation Breakout

Description:
    Closed-bar outputs for Consolidation zones + Breakout.
    First finite candle on the reference path (one-based):
    cons_high=1, cons_low=1.
    Event or state columns: consolidating, cons_long, cons_short.

Sources:
    Apicode, Pine Script v6, archive 22718, revision 190518.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/K50esXWb_Consolidation%20zones%20%2B%20Breakout.pine

Formula:
    Sustained narrow range relative to ATR followed by a close outside the prior zone.

Availability:
    Leading missing rows on the default reference input: 0
    (cons_high, cons_low, consolidating, cons_long, cons_short). A zero flag can precede valid
    inputs. Evaluate signals on closed candles.

Interpretation:
    Read cons_long, cons_short as directional conditions. Check the preceding candle to
    distinguish a new activation from a continuing condition.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 10.
    - min_bars (int): Min bars in bars. Default is 8.
    - atr_length (int): Atr length in bars. Default is 14.
    - multiplier (float): Multiplier coefficient. Default is 2.7.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns cons_high, cons_low, consolidating, cons_long, cons_short.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    cons_high:
        Calculation in local variables: highest(high, length)
    cons_low:
        Calculation in local variables: lowest(low, length)
    consolidating:
        One when since(~(cons_high - cons_low < limit)) >= min_bars, otherwise zero.
    cons_long:
        One when ended & (close > cons_high.shift()), otherwise zero.
    cons_short:
        One when ended & (close < cons_low.shift()), otherwise zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['cons_high', 'cons_low', 'consolidating', 'cons_long', 'cons_short']
    df[columns] = bta.consolidation_breakout(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.consolidation_breakout(length=12, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.consolidation_breakout(df['high'], df['low'], df['close'])
    feature = result['cons_high']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("consolidation_breakout", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(consolidation_breakout)


if __name__ == "__main__":
    test()
