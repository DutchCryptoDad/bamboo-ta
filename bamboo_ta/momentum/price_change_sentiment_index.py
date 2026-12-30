"""Independent calculation for archive study 111615."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def price_change_sentiment_index(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    smooth: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate price change sentiment index at candle close."""
    positive(smooth=smooth)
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

    # Scale the close change by the current candle range, map it around 50, clip to 0 through
    # 100 and average.
    score = (50 + 50 * ratio(close.diff(), high - low)).clip(0, 100)
    price_sentiment = score.rolling(smooth).mean()
    result = pd.DataFrame(
        {
            "price_sentiment": price_sentiment,
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


price_change_sentiment_index.__doc__ = """
Name:
    Price Change Sentiment Index [tradeviZion]

Description:
    A gap can saturate the score. Zero ranges invalidate the affected windows.
    Earliest meaningful default value or event on a dense series: candle 4.

Sources:
    TradeVizion, Pine Script v6, archive 111615, revision 206836.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/Y7fvCql7_Price%20Change%20Sentiment%20Index%20%5BtradeviZion%5D.pine

Formula:
    Scale the close change by the current candle range, map it around 50, clip to 0
    through 100 and average.

Availability:
    Leading missing rows on the default reference input: 3
    (price_sentiment). A zero flag can precede valid inputs. Evaluate signals on closed
    candles.

Interpretation:
    Use price_sentiment as the Price Change Sentiment Index [tradeviZion] output. Compare
    consecutive valid observations on the original candle index.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - smooth (int): Smoothing window. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns price_sentiment.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    price_sentiment:
        Calculation in local variables: score.rolling(smooth).mean()

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['price_sentiment']
    df[columns] = bta.price_change_sentiment_index(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.price_change_sentiment_index(smooth=7, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.price_change_sentiment_index(df['high'], df['low'], df['close'])
    feature = result['price_sentiment']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("price_change_sentiment_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(price_change_sentiment_index)


if __name__ == "__main__":
    test()
