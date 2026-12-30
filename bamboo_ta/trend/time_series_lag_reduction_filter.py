"""Independent calculation for archive study 122352."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_stats import ema, positive_log, ratio
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def time_series_lag_reduction_filter(
    close: pd.Series,
    length: int = 100,
    reduction: float = 20.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate time series lag reduction filter at candle close."""
    positive(length=length)
    bounded(reduction, 1, 100)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # Seed the EMA with the first length observed closes. Multiply it by its latest growth
    # factor raised to the reduction power. Extrapolation can overshoot.
    lag_ema = ema(close, length)
    growth = positive_log(ratio(lag_ema, lag_ema.shift()))
    with np.errstate(over="ignore"):
        lag_filtered = (lag_ema * np.exp(reduction * growth)).replace([np.inf, -np.inf], np.nan)
    result = pd.DataFrame(
        {
            "lag_filtered": lag_filtered,
            "lag_ema": lag_ema,
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


time_series_lag_reduction_filter.__doc__ = """
Name:
    Time Series Lag Reduction Filter by Cryptorhythms

Description:
    The filtered value starts one bar after the EMA (default candle 101). Invalid
    growth factors yield NaN.
    Earliest meaningful default value or event on a dense series: candle 100.

Sources:
    theheirophant, Pine Script v4, archive 122352, revision 220277.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/juMBqtQk_Time%20Series%20Lag%20Reduction%20Filter%20by%20Cryptorhythms.pine

Formula:
    Seed the EMA with the first length observed closes. Multiply it by its
    latest growth factor raised to the reduction power. Extrapolation can overshoot.

Availability:
    Leading missing rows on the default reference input: 100
    (lag_filtered); 99 (lag_ema). A zero flag can precede valid inputs. Evaluate signals on
    closed candles.

Interpretation:
    Read lag_filtered alongside lag_ema on the same row. The individual fields are described
    below.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Calculation window. Default is 100.
    - reduction (float): Extrapolation exponent. Default is 20.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns lag_filtered, lag_ema.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    lag_filtered:
        Calculation in local variables: (lag_ema * np.exp(reduction * growth)).replace([np.inf,
        -np.inf], np.nan)
    lag_ema:
        Calculation in local variables: ema(close, length)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['lag_filtered', 'lag_ema']
    df[columns] = bta.time_series_lag_reduction_filter(df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.time_series_lag_reduction_filter(length=35, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.time_series_lag_reduction_filter(df['close'])
    feature = result['lag_filtered']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("time_series_lag_reduction_filter", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(time_series_lag_reduction_filter)


if __name__ == "__main__":
    test()
