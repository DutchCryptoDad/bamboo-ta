"""Independent calculation for archive study 18598."""

import pandas as pd

from bamboo_ta._pine_stats import ema, ratio
from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def larry_williams_proxy_index(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 8,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate larry williams proxy index at candle close."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            high,
            low,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)

    # Seed the EMA with the mean of the first length open-minus-close values. Divide by Wilder
    # ATR, scale by 50 and add 50.
    lwpi = 50 + 50 * ratio(ema(open_ - close, length), chart_atr(high, low, close, length))
    result = pd.DataFrame(
        {
            "lwpi": lwpi,
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


larry_williams_proxy_index.__doc__ = """
Name:
    [Adapted] Larry Williams Proxy Index (LWPI) [Loxx]

Description:
    Values above 50 indicate downward body pressure. Values are not clipped.
    Earliest meaningful default value or event on a dense series: candle 8.

Sources:
    loxx, Pine Script v5, archive 18598, revision 32632.
    https://github.com/renessancek/tradingview_indicators/blob/05fc1f4897bf6ff939e88f493f677d7a3809afa4/indicators/larry_williams_proxy_index_%28lwpi%29_%5Bloxx%5D_adapted.pine

Formula:
    Seed the EMA with the mean of the first length open-minus-close values.
    Divide by Wilder ATR, scale by 50 and add 50.

Availability:
    Leading missing rows on the default reference input: 7
    (lwpi). A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Use lwpi as the [Adapted] Larry Williams Proxy Index (LWPI) [Loxx] output. Compare
    consecutive valid observations on the original candle index.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Calculation window. Default is 8.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns lwpi.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    lwpi:
        Calculation in local variables: 50 + 50 * ratio(ema(open_ - close, length),
        chart_atr(high, low, close, length))

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['lwpi']
    df[columns] = bta.larry_williams_proxy_index(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.larry_williams_proxy_index(length=5, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.larry_williams_proxy_index(df['open'], df['high'], df['low'], df['close'])
    feature = result['lwpi']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("larry_williams_proxy_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(larry_williams_proxy_index)


if __name__ == "__main__":
    test()
