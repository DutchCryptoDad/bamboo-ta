"""Closed-bar Extreme Engulfing calculation."""

import pandas as pd
from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_windows import positive, bounded
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def extreme_engulfing(
    open_: pd.Series,
    close: pd.Series,
    length: int = 30,
    factor: float = 3.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Extreme Engulfing."""
    positive(length=length)
    bounded(factor, 1e-15)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    close = close.astype(float)
    # Require a reversal beyond the previous open with body magnitude at least the factor times
    # the previous body. Combine each raw flag with its prior close extreme in the current
    # window.
    body = close - open_
    large_body = body.abs() >= body.shift().abs() * factor
    bullish = large_body & (body.shift() < 0) & (close > open_.shift())
    bearish = large_body & (body.shift() > 0) & (close < open_.shift())
    at_low = close.shift() <= lowest(close, length)
    at_high = close.shift() >= highest(close, length)
    values = (bullish, bearish, at_low, at_high, bullish & at_low, bearish & at_high)
    result = pd.DataFrame(
        dict(
            zip(
                [
                    "eeng_bull",
                    "eeng_bear",
                    "eeng_downtrend",
                    "eeng_uptrend",
                    "eeng_long",
                    "eeng_short",
                ],
                values,
                strict=True,
            )
        ),
        index=open_.index,
    )
    for column in [
        "eeng_bull",
        "eeng_bear",
        "eeng_downtrend",
        "eeng_uptrend",
        "eeng_long",
        "eeng_short",
    ]:
        result[column] = result[column].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


extreme_engulfing.__doc__ = """
Name:
    Extreme Engulfing

Description:
    Require a reversal beyond the previous open with body magnitude at least the factor times
    the previous body. Combine each raw flag with its prior close extreme in the current
    window.
    First non-missing values on the default reference path (one-based): eeng_bull=1, eeng_bear=1, eeng_downtrend=1, eeng_uptrend=1, eeng_long=1, eeng_short=1.

Sources:
    zidniagni, Pine Script v4, archive 130635, revision 230577 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/sp13E6lH_Zidni%20BullEngulf%20BearEngulf.pine

Formula:
    Require a reversal beyond the previous open with body magnitude at least the factor times the previous body. Combine each raw flag with its prior close extreme in the current window.

Availability:
    Leading missing rows on the default reference input: 0
    (eeng_bull, eeng_bear, eeng_downtrend, eeng_uptrend, eeng_long, eeng_short). A zero flag
    can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Bull and bear are raw reversal patterns. Downtrend and uptrend test the previous close
    against current rolling extremes. Long and short require both the relevant pattern and its
    extreme.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 30.
    - factor (float): Factor. Default is 3.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns eeng_bull, eeng_bear, eeng_downtrend, eeng_uptrend, eeng_long, eeng_short.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    eeng_bull:
        Calculation in local variables: large_body & (body.shift() < 0) & (close > open_.shift())
    eeng_bear:
        Calculation in local variables: large_body & (body.shift() > 0) & (close < open_.shift())
    eeng_downtrend:
        Calculation in local variables: close.shift() <= lowest(close, length)
    eeng_uptrend:
        Calculation in local variables: close.shift() >= highest(close, length)
    eeng_long:
        Calculation in local variables: bullish & at_low
    eeng_short:
        Calculation in local variables: bearish & at_high

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['eeng_bull', 'eeng_bear', 'eeng_downtrend', 'eeng_uptrend', 'eeng_long', 'eeng_short']] = bta.extreme_engulfing(df['open'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.extreme_engulfing(length=32, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.extreme_engulfing(df['open'], df['close'])
    feature = result['eeng_bull']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("extreme_engulfing", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(extreme_engulfing)


if __name__ == "__main__":
    test()
