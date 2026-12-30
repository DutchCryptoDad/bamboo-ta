"""Closed-candle Smart Money Interest Index calculations."""

import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up, highest
from bamboo_ta._pine_stats import ratio, rsi
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def smart_money_interest_index(
    close: pd.Series,
    volume: pd.Series,
    length: int = 25,
    flow: int = 14,
    span: int = 500,
    threshold: float = 0.9,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare the RSI of volume-conditioned price indices with their recent peak ratio."""
    positive(length=length)
    positive(flow=flow)
    positive(span=span)
    bounded(threshold, 0)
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
    bounded(threshold, 0, 1)

    def flow_index(mask):
        idx = ratio(close, close.shift()).where(mask, 1.0).cumprod()
        return rsi(idx - ema(idx, 255), flow)

    score = (
        ratio(flow_index(volume.diff() < 0), flow_index(volume.diff() > 0)).rolling(length).sum()
    )
    x = ratio(score, highest(score, span))
    values = x, cross_up(x - threshold), cross_down(x - threshold)
    result = pd.DataFrame(
        dict(zip(["smii_value", "smii_enter", "smii_exit"], values, strict=True)), index=close.index
    )
    for label in ["smii_enter", "smii_exit"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


smart_money_interest_index.__doc__ = """
Name:
    Smart Money Interest Index

Description:
    Compare the RSI of volume-conditioned price indices with their recent peak ratio.

Sources:
    Smart Money Interest Index [AlgoAlpha] by AlgoAlpha, Pine v5, revision 225320 (MPL-2.0).
    https://www.tradingview.com/script/oBwmJW5g-Smart-Money-Interest-Index-AlgoAlpha/

Formula:
    Compound close returns separately on increasing and decreasing volume. Remove a 255-bar
    EMA and divide negative-index RSI by positive-index RSI. Normalize the full rolling sum by
    its own available peak, unlike the joint buy and sell scale in Smart Money Volume Index.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Normalized interest. Compare consecutive valid observations.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - volume (pd.Series): Aligned candle volume values.
    - length (int): Main lookback in bars. Default is 25.
    - flow (int): Flow period. Default is 14.
    - span (int): Secondary lookback. Default is 500.
    - threshold (float): Non-negative signal boundary. Default is 0.9.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns smii_value, smii_enter, smii_exit. Empty input returns None. A
    prefix adds prefix_ before each column.

Column meaning + practical usage:
    smii_value:
        Normalized interest.
    smii_enter:
        Interest crosses above threshold.
    smii_exit:
        Interest crosses below threshold.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['smii_value', 'smii_enter', 'smii_exit']] = bta.smart_money_interest_index(df['close'], df['volume'])

    # Method 2: Inspect one output
    result = bta.smart_money_interest_index(df['close'], df['volume'])
    feature = result['smii_value']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.smart_money_interest_index(length=27, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("smart_money_interest_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(smart_money_interest_index)


if __name__ == "__main__":
    test()
