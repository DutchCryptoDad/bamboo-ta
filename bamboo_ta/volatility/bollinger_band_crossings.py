"""Closed-bar Bollinger Band Crossings calculation for Expansion 004."""

import pandas as pd

from bamboo_ta._pine_series import mean, cross_up, cross_down
from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def bollinger_band_crossings(
    close: pd.Series,
    length: int = 20,
    multiplier: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Bollinger Band Crossings."""
    positive(length=length)
    bounded(multiplier, 0)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # Signal crossings of either population deviation band in the same direction.
    bbc_basis = mean(close, length)
    _width = deviation(close, length) * multiplier
    bbc_upper = bbc_basis + _width
    bbc_lower = bbc_basis - _width
    bbc_buy = (cross_up(close - bbc_upper) | cross_up(close - bbc_lower)).astype(int)
    bbc_sell = (cross_down(close - bbc_upper) | cross_down(close - bbc_lower)).astype(int)
    result = pd.DataFrame(
        {
            "bbc_basis": bbc_basis,
            "bbc_upper": bbc_upper,
            "bbc_lower": bbc_lower,
            "bbc_buy": bbc_buy,
            "bbc_sell": bbc_sell,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


bollinger_band_crossings.__doc__ = """
Name:
    Bollinger Band Crossings

Description:
    Signal crossings of either population deviation band in the same direction.
    First non-missing values on the default reference path (one-based): bbc_basis=20, bbc_upper=20, bbc_lower=20, bbc_buy=1, bbc_sell=1.

Sources:
    lilothebest, Pine Script v3, archive 96783, revision 188522 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/IIstozU1_BB_BB%20%2B%20Alerts.pine

Formula:
    Signal crossings of either population deviation band in the same direction.

Availability:
    Leading missing rows on the default reference input: 19
    (bbc_basis, bbc_upper, bbc_lower); 0 (bbc_buy, bbc_sell). A zero flag can precede valid
    inputs. Evaluate signals on closed candles.

Interpretation:
    Read bbc_buy, bbc_sell as directional conditions. Check the preceding candle to
    distinguish a new activation from a continuing condition.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - multiplier (float): Scale factor. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns bbc_basis, bbc_upper, bbc_lower, bbc_buy, bbc_sell.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    bbc_basis:
        Calculation in local variables: mean(close, length)
    bbc_upper:
        Calculation in local variables: bbc_basis + _width
    bbc_lower:
        Calculation in local variables: bbc_basis - _width
    bbc_buy:
        Calculation in local variables: (cross_up(close - bbc_upper) | cross_up(close -
        bbc_lower)).astype(int)
    bbc_sell:
        Calculation in local variables: (cross_down(close - bbc_upper) | cross_down(close -
        bbc_lower)).astype(int)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['bbc_basis', 'bbc_upper', 'bbc_lower', 'bbc_buy', 'bbc_sell']] = bta.bollinger_band_crossings(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.bollinger_band_crossings(length=23, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.bollinger_band_crossings(df['close'])
    feature = result['bbc_basis']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("bollinger_band_crossings", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(bollinger_band_crossings)


if __name__ == "__main__":
    test()
