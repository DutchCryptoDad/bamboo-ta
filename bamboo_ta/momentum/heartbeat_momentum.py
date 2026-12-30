"""Closed-bar Heartbeat Momentum calculation for Expansion 004."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def heartbeat_momentum(
    close: pd.Series,
    short_window: int = 5,
    long_window: int = 20,
    threshold: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Heartbeat Momentum."""
    positive(short_window=short_window, long_window=long_window)
    bounded(threshold, 0)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # Compare the moving average spread to symmetric multiples of its own population deviation.
    hb_short = mean(close, short_window)
    hb_long = mean(close, long_window)
    hb_spread = hb_short - hb_long
    _limit = threshold * deviation(hb_spread, long_window)
    hb_buy = (hb_spread > _limit).astype(int)
    hb_sell = (hb_spread < -_limit).astype(int)
    result = pd.DataFrame(
        {
            "hb_short": hb_short,
            "hb_long": hb_long,
            "hb_spread": hb_spread,
            "hb_buy": hb_buy,
            "hb_sell": hb_sell,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


heartbeat_momentum.__doc__ = """
Name:
    Heartbeat Momentum

Description:
    Compare the moving average spread to symmetric multiples of its own population deviation.
    First non-missing values on the default reference path (one-based): hb_short=5, hb_long=20, hb_spread=20, hb_buy=1, hb_sell=1.

Sources:
    Phi11yT, Pine Script v5, archive 124740, revision 223236 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/mQrHXeIv_Heartbeat%20Momentum%20-%20Beta.pine

Formula:
    Compare the moving average spread to symmetric multiples of its own population deviation.

Availability:
    Leading missing rows on the default reference input: 4
    (hb_short); 19 (hb_long, hb_spread); 0 (hb_buy, hb_sell). A zero flag can precede valid
    inputs. Evaluate signals on closed candles.

Interpretation:
    Read hb_short, hb_long, hb_buy, hb_sell as directional conditions. Check the preceding
    candle to distinguish a new activation from a continuing condition.

Parameters:
    - close (pd.Series): Candle close values.
    - short_window (int): Short window in bars. Default is 5.
    - long_window (int): Long window in bars. Default is 20.
    - threshold (float): Comparison level. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hb_short, hb_long, hb_spread, hb_buy, hb_sell.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    hb_short:
        Calculation in local variables: mean(close, short_window)
    hb_long:
        Calculation in local variables: mean(close, long_window)
    hb_spread:
        Calculation in local variables: hb_short - hb_long
    hb_buy:
        Calculation in local variables: (hb_spread > _limit).astype(int)
    hb_sell:
        Calculation in local variables: (hb_spread < -_limit).astype(int)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['hb_short', 'hb_long', 'hb_spread', 'hb_buy', 'hb_sell']] = bta.heartbeat_momentum(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.heartbeat_momentum(short_window=7, threshold=1.2, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.heartbeat_momentum(df['close'])
    feature = result['hb_short']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("heartbeat_momentum", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(heartbeat_momentum)


if __name__ == "__main__":
    test()
