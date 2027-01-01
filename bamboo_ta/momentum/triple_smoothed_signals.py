"""Closed-candle Triple Smoothed Signals calculations."""

import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def triple_smoothed_signals(
    close: pd.Series,
    length: int = 7,
    signal: int = 12,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Identify crosses after suppressing short movements with three successive EMAs."""
    positive(length=length)
    positive(signal=signal)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    main = ema(ema(ema(close, length), length), length)
    line = ema(main, signal)
    values = main, line, cross_up(main - line), cross_down(main - line)
    result = pd.DataFrame(
        dict(zip(["tss_main", "tss_signal", "tss_buy", "tss_sell"], values, strict=True)),
        index=close.index,
    )
    for label in ["tss_buy", "tss_sell"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


triple_smoothed_signals.__doc__ = """
Name:
    Triple Smoothed Signals

Description:
    Identify crosses after suppressing short movements with three successive EMAs.

Sources:
    Triple Smoothed Signals [AlgoAlpha] by AlgoAlpha, Pine v6, revision 185564 (MPL-2.0).
    https://www.tradingview.com/script/FoMINXVf-Triple-Smoothed-Signals-AlgoAlpha/

Formula:
    Apply three EMAs to close then a fourth to the result using the signal period. This
    implements the exponential source configuration. Both lines begin on the first candle.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Triple smoothed price. Compare consecutive valid observations.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - length (int): Main lookback in bars. Default is 7.
    - signal (int): Signal smoothing period. Default is 12.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns tss_main, tss_signal, tss_buy, tss_sell. Empty input returns None. A
    prefix adds prefix_ before each column.

Column meaning + practical usage:
    tss_main:
        Triple smoothed price.
    tss_signal:
        Signal EMA.
    tss_buy:
        Main crosses above signal.
    tss_sell:
        Main crosses below signal.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['tss_main', 'tss_signal', 'tss_buy', 'tss_sell']] = bta.triple_smoothed_signals(df['close'])

    # Method 2: Inspect one output
    result = bta.triple_smoothed_signals(df['close'])
    feature = result['tss_main']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.triple_smoothed_signals(length=9, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("triple_smoothed_signals", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(triple_smoothed_signals)


if __name__ == "__main__":
    test()
