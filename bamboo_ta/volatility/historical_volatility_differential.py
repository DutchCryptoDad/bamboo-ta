"""Independent calculation for archive study 105311."""

import pandas as pd

from bamboo_ta._pine_stats import deviation, positive_log, ratio, weighted
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def historical_volatility_differential(
    close: pd.Series,
    fast: int = 26,
    slow: int = 130,
    smooth: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate historical volatility differential at candle close."""
    positive(fast=fast, slow=slow, smooth=smooth)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # Compare short and long population deviations of log returns as a percentage of the long
    # deviation and smooth with linear weights.
    returns = positive_log(ratio(close, close.shift()))
    base = deviation(returns, slow)
    spread = 100 * ratio(deviation(returns, fast) - base, base)
    hv_differential = weighted(spread, smooth)
    result = pd.DataFrame(
        {
            "hv_differential": hv_differential,
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


historical_volatility_differential.__doc__ = """
Name:
    Historical Volatility

Description:
    The common annualization cancels. Zero long deviation is undefined.
    Earliest meaningful default value or event on a dense series: candle 140.

Sources:
    warrior504th, Pine Script v4, archive 105311, revision 199054.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/RKlYbqyO_Historical%20Volatility.pine

Formula:
    Compare short and long population deviations of log returns as a percentage of
    the long deviation and smooth with linear weights.

Availability:
    Leading missing rows on the default reference input: 139
    (hv_differential). A zero flag can precede valid inputs. Evaluate signals on closed
    candles.

Interpretation:
    Use hv_differential as the Historical Volatility output. Compare consecutive valid
    observations on the original candle index.

Parameters:
    - close (pd.Series): Candle close values.
    - fast (int): Short window. Default is 26.
    - slow (int): Long window. Default is 130.
    - smooth (int): Smoothing window. Default is 10.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hv_differential.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    hv_differential:
        Calculation in local variables: weighted(spread, smooth)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['hv_differential']
    df[columns] = bta.historical_volatility_differential(df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.historical_volatility_differential(fast=12, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.historical_volatility_differential(df['close'])
    feature = result['hv_differential']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("historical_volatility_differential", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(historical_volatility_differential)


if __name__ == "__main__":
    test()
