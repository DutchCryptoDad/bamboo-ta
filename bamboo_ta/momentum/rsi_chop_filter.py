"""RSI Chop Filter for closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up
from bamboo_ta._pine_stats import rsi
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def rsi_chop_filter(
    close: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Identify neutral and extreme RSI regimes independently of exit events."""
    positive(length=length)
    if any(verify_series(series, 1) is None for series in (close,)):
        return None
    close = close.astype(float)
    # Wilder RSI needs length changes.
    score = rsi(close, length)
    values = (
        score,
        (score > 40) & (score < 60),
        (score > 45) & (score < 55),
        score < 30,
        score > 70,
        cross_up(score - 30),
        cross_down(score - 70),
    )
    result = pd.DataFrame(
        dict(
            zip(
                ["rch_rsi", "rch_chop", "rch_tight", "rch_low", "rch_high", "rch_buy", "rch_sell"],
                values,
                strict=True,
            )
        ),
        index=close.index,
    )
    for label in ["rch_chop", "rch_tight", "rch_low", "rch_high", "rch_buy", "rch_sell"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


rsi_chop_filter.__doc__ = """
Name:
    RSI Chop Filter

Description:
    Identify neutral and extreme RSI regimes independently of exit events.

Sources:
    RSI chop filter by colinmck, Pine v4, revision 214544 (MPL-2.0).
    https://www.tradingview.com/script/epIl7Zy6-RSI-chop-filter/

Formula:
    Wilder RSI needs length changes. Use open intervals 40 to 60 and 45 to 55. Trigger on re-
    entry through 30 or 70.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    Read warm-up behavior in Formula.
    An initial zero flag does not imply readiness.

Interpretation:
    RSI. Read flags on the bar that confirms the condition.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - length (int): Primary observation window or period. Default is 14.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rch_rsi, rch_chop, rch_tight, rch_low, rch_high, rch_buy, rch_sell.
    Empty input returns None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    rch_rsi:
        RSI.
    rch_chop:
        Neutral zone.
    rch_tight:
        Tight neutral zone.
    rch_low:
        Below 30.
    rch_high:
        Above 70.
    rch_buy:
        Cross above 30.
    rch_sell:
        Cross below 70.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rch_rsi', 'rch_chop', 'rch_tight', 'rch_low', 'rch_high', 'rch_buy', 'rch_sell']] = bta.rsi_chop_filter(df['close'])

    # Method 2: Inspect one output
    result = bta.rsi_chop_filter(df['close'])
    feature = result['rch_rsi']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.rsi_chop_filter(length=16, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rsi_chop_filter", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Inspect event rows with result.loc[result['rch_sell'] != 0].
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(rsi_chop_filter)


if __name__ == "__main__":
    test()
