"""Independent calculation for archive study 124433."""

import pandas as pd

from bamboo_ta._pine_stats import rank, ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def varadi_oscillator(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    rank_length: int = 14,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate varadi oscillator at candle close."""
    positive(rank_length=rank_length, length=length)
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

    # Average close divided by the high-low midpoint, then rank the average against preceding
    # observations.
    relative = ratio(close, (high + low) / 2)
    dvo = rank(relative.rolling(length).mean(), rank_length)
    result = pd.DataFrame(
        {
            "dvo": dvo,
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


varadi_oscillator.__doc__ = """
Name:
    Varadi Oscillator

Description:
    Count ties. Unseeded prior averages count only in the denominator.
    Earliest meaningful default value or event on a dense series: candle 15.

Sources:
    alexgrover, Pine Script v4, archive 124433, revision 222866.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/m5lVzOkh_Varadi%20Oscillator.pine

Formula:
    Average close divided by the high-low midpoint, then rank the average against
    preceding observations.

Availability:
    Leading missing rows on the default reference input: 14
    (dvo). A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Use dvo as the Varadi Oscillator output. Compare consecutive valid observations on the
    original candle index.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - rank_length (int): Prior observations for ranking. Default is 14.
    - length (int): Calculation window. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dvo.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    dvo:
        Calculation in local variables: rank(relative.rolling(length).mean(), rank_length)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['dvo']
    df[columns] = bta.varadi_oscillator(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.varadi_oscillator(rank_length=10, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.varadi_oscillator(df['high'], df['low'], df['close'])
    feature = result['dvo']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("varadi_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(varadi_oscillator)


if __name__ == "__main__":
    test()
