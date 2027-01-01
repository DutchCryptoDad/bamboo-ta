"""Closed-bar Buy Sell Volume Period calculation for Expansion 004."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def buy_sell_volume_period(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Buy Sell Volume Period."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)

    # Split volume by close location. Flat candles contribute zero on each side. Sum the
    # trailing allocations.
    _span = high - low
    bsvp_buy = ratio(volume * (close - low), _span).mask(_span == 0, 0.0)
    bsvp_sell = ratio(volume * (high - close), _span).mask(_span == 0, 0.0)
    bsvp_sum_buy = bsvp_buy.rolling(length).sum()
    bsvp_sum_sell = bsvp_sell.rolling(length).sum()
    result = pd.DataFrame(
        {
            "bsvp_buy": bsvp_buy,
            "bsvp_sell": bsvp_sell,
            "bsvp_sum_buy": bsvp_sum_buy,
            "bsvp_sum_sell": bsvp_sum_sell,
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


buy_sell_volume_period.__doc__ = """
Name:
    Buy Sell Volume Period

Description:
    Split volume by close location. Flat candles contribute zero on each side. Sum the
    trailing allocations.
    First non-missing values on the default reference path (one-based): bsvp_buy=1, bsvp_sell=1, bsvp_sum_buy=14, bsvp_sum_sell=14.

Sources:
    AVKcrypto, Pine Script v6, archive 121287, revision 218947 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/ikakGo8Y_BS%20with%20Period.pine

Formula:
    Split volume by close location. Flat candles contribute zero on each side. Sum the trailing allocations.

Availability:
    Leading missing rows on the default reference input: 0
    (bsvp_buy, bsvp_sell); 13 (bsvp_sum_buy, bsvp_sum_sell). A zero flag can precede valid
    inputs. Evaluate signals on closed candles.

Interpretation:
    Read bsvp_buy, bsvp_sell, bsvp_sum_buy, bsvp_sum_sell as directional conditions. Check the
    preceding candle to distinguish a new activation from a continuing condition.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns bsvp_buy, bsvp_sell, bsvp_sum_buy, bsvp_sum_sell.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    bsvp_buy:
        Calculation in local variables: ratio(volume * (close - low), _span).mask(_span == 0, 0.0)
    bsvp_sell:
        Calculation in local variables: ratio(volume * (high - close), _span).mask(_span == 0,
        0.0)
    bsvp_sum_buy:
        Calculation in local variables: bsvp_buy.rolling(length).sum()
    bsvp_sum_sell:
        Calculation in local variables: bsvp_sell.rolling(length).sum()

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['bsvp_buy', 'bsvp_sell', 'bsvp_sum_buy', 'bsvp_sum_sell']] = bta.buy_sell_volume_period(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.buy_sell_volume_period(length=17, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.buy_sell_volume_period(df['high'], df['low'], df['close'], df['volume'])
    feature = result['bsvp_buy']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("buy_sell_volume_period", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(buy_sell_volume_period)


if __name__ == "__main__":
    test()
