"""Closed-bar calculation for archive study 110721."""

import pandas as pd

from bamboo_ta._pine_stats import rsi
from bamboo_ta._pine_series import roc
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def momentum_pinball(
    close: pd.Series,
    roc_length: int = 1,
    length: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate momentum pinball."""
    positive(roc_length=roc_length, length=length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # RSI of percentage momentum with 30 and 70 setup levels.
    pinball = rsi(roc(close, roc_length), length)
    pinball_buy = pinball < 30
    pinball_sell = pinball > 70
    result = pd.DataFrame(
        {
            "pinball": pinball,
            "pinball_buy": pinball_buy.astype(int),
            "pinball_sell": pinball_sell.astype(int),
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


momentum_pinball.__doc__ = """
Name:
    Momentum Pinball

Description:
    Closed-bar outputs for Momentum Pinball.
    First finite candle on the reference path (one-based):
    pinball=5.
    Event or state columns: pinball_buy, pinball_sell.

Sources:
    STOPLOZS, Pine Script v4, archive 110721, revision 205730.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/X9zMa5Fn_Momentum%20Pinball.pine

Formula:
    RSI of percentage momentum with 30 and 70 setup levels.

Availability:
    Leading missing rows on the default reference input: 4
    (pinball); 0 (pinball_buy, pinball_sell). A zero flag can precede valid inputs. Evaluate
    signals on closed candles.

Interpretation:
    Read pinball_buy, pinball_sell as directional conditions. Check the preceding candle to
    distinguish a new activation from a continuing condition.

Parameters:
    - close (pd.Series): Candle close values.
    - roc_length (int): Roc length in bars. Default is 1.
    - length (int): Length in bars. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pinball, pinball_buy, pinball_sell.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    pinball:
        Calculation in local variables: rsi(roc(close, roc_length), length)
    pinball_buy:
        One when pinball < 30, otherwise zero.
    pinball_sell:
        One when pinball > 70, otherwise zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['pinball', 'pinball_buy', 'pinball_sell']
    df[columns] = bta.momentum_pinball(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.momentum_pinball(roc_length=3, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.momentum_pinball(df['close'])
    feature = result['pinball']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("momentum_pinball", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(momentum_pinball)


if __name__ == "__main__":
    test()
