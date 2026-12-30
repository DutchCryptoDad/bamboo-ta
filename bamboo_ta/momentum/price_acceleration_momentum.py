"""Closed-bar calculation for archive study 83526."""

import pandas as pd

from bamboo_ta._pine_stats import rsi
from bamboo_ta._pine_series import average
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def price_acceleration_momentum(
    close: pd.Series,
    length: int = 14,
    smoothing: int = 9,
    mode: str = "rma",
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate price acceleration momentum."""
    positive(length=length, smoothing=smoothing)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # Smoothed triple RSI centered at 50.
    pam = average(rsi(rsi(rsi(close, length), length), length), smoothing, mode) - 50
    result = pd.DataFrame(
        {
            "pam": pam,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


price_acceleration_momentum.__doc__ = """
Name:
    Price Acceleration Momentum

Description:
    Closed-bar outputs for Price Acceleration Momentum [PAM].
    First finite candle on the reference path (one-based):
    pam=51.

Sources:
    dardygook, Pine Script v4, archive 83526, revision 172216.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/44yUlsUB_Price%20Acceleration%20Momentum%20%5BPAM%5D.pine

Formula:
    Smoothed triple RSI centered at 50.

Availability:
    Leading missing rows on the default reference input: 50
    (pam). A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Use pam as the Price Acceleration Momentum output. Compare consecutive valid observations
    on the original candle index.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 14.
    - smoothing (int): Smoothing in bars. Default is 9.
    - mode (str): One of ema, sma, wma or rma. Default is 'rma'.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pam.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    pam:
        Calculation in local variables: average(rsi(rsi(rsi(close, length), length), length),
        smoothing, mode) - 50

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['pam']
    df[columns] = bta.price_acceleration_momentum(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.price_acceleration_momentum(length=16, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.price_acceleration_momentum(df['close'])
    feature = result['pam']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("price_acceleration_momentum", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(price_acceleration_momentum)


if __name__ == "__main__":
    test()
