"""Independent calculation for archive study 127716."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def dirty_market_index(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 100,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate dirty market index at candle close."""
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

    # Average the fraction of total candle range occupied by both shadows.
    dirty_index = (1 - ratio((open_ - close).abs(), high - low)).rolling(length).mean()
    result = pd.DataFrame(
        {
            "dirty_index": dirty_index,
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


dirty_market_index.__doc__ = """
Name:
    Dirty Market Index

Description:
    A large fraction indicates small bodies relative to the range. Flat candles are
    undefined.
    Earliest meaningful default value or event on a dense series: candle 100.

Sources:
    Mahdi_Fatemi1998, Pine Script v6, archive 127716, revision 226914.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/pas3Wenv_Dirty%20Market%20Index.pine

Formula:
    Average the fraction of total candle range occupied by both shadows.

Availability:
    Leading missing rows on the default reference input: 99
    (dirty_index). A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Use dirty_index as the Dirty Market Index output. Compare consecutive valid observations
    on the original candle index.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Calculation window. Default is 100.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dirty_index.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    dirty_index:
        Calculation in local variables: (1 - ratio((open_ - close).abs(), high -
        low)).rolling(length).mean()

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['dirty_index']
    df[columns] = bta.dirty_market_index(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.dirty_market_index(length=25, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.dirty_market_index(df['open'], df['high'], df['low'], df['close'])
    feature = result['dirty_index']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("dirty_market_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(dirty_market_index)


if __name__ == "__main__":
    test()
