"""Closed-bar Aegis Quantum Volatility Band calculation for Expansion 004."""

import pandas as pd

from bamboo_ta._pine_series import mean, cross_up, cross_down
from bamboo_ta._pine_stats import ratio, deviation
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def aegis_quantum_volatility_band(
    close: pd.Series,
    length: int = 20,
    inner: float = 2.0,
    outer: float = 3.0,
    squeeze_length: int = 100,
    squeeze_ratio: float = 0.8,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Aegis Quantum Volatility Band."""
    positive(length=length, squeeze_length=squeeze_length)
    bounded(inner, 0)
    bounded(outer, 0)
    bounded(squeeze_ratio, 0)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # Build two pairs of deviation rails. Compare relative inner width to its scaled average.
    # Breakout events do not require a squeeze.
    aq_basis = mean(close, length)
    _dev = deviation(close, length)
    aq_upper1 = aq_basis + inner * _dev
    aq_lower1 = aq_basis - inner * _dev
    aq_upper2 = aq_basis + outer * _dev
    aq_lower2 = aq_basis - outer * _dev
    _width = ratio(aq_upper1 - aq_lower1, aq_basis)
    aq_squeeze = (_width < mean(_width, squeeze_length) * squeeze_ratio).astype(int)
    aq_long = cross_up(close - aq_upper1).astype(int)
    aq_short = cross_down(close - aq_lower1).astype(int)
    result = pd.DataFrame(
        {
            "aq_basis": aq_basis,
            "aq_upper1": aq_upper1,
            "aq_lower1": aq_lower1,
            "aq_upper2": aq_upper2,
            "aq_lower2": aq_lower2,
            "aq_squeeze": aq_squeeze,
            "aq_long": aq_long,
            "aq_short": aq_short,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


aegis_quantum_volatility_band.__doc__ = """
Name:
    Aegis Quantum Volatility Band

Description:
    Build two pairs of deviation rails. Compare relative inner width to its scaled average.
    Breakout events do not require a squeeze.
    First non-missing values on the default reference path (one-based): aq_basis=20, aq_upper1=20, aq_lower1=20, aq_upper2=20, aq_lower2=20, aq_squeeze=1, aq_long=1, aq_short=1.

Sources:
    wjdtks255, Pine Script v6, archive 131327, revision 231460 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/taQw02pe_Aegis%20Quantum%20Volatility%20Band%20%5Bwjdtks255%5D.pine

Formula:
    Build two pairs of deviation rails. Compare relative inner width to its scaled average. Breakout events do not require a squeeze.

Availability:
    Leading missing rows on the default reference input: 19
    (aq_basis, aq_upper1, aq_lower1, aq_upper2, aq_lower2); 0 (aq_squeeze, aq_long, aq_short).
    A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Read aq_long, aq_short as directional conditions. Check the preceding candle to
    distinguish a new activation from a continuing condition.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - inner (float): Inner width factor. Default is 2.0.
    - outer (float): Outer width factor. Default is 3.0.
    - squeeze_length (int): Squeeze length in bars. Default is 100.
    - squeeze_ratio (float): Compression factor. Default is 0.8.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns aq_basis, aq_upper1, aq_lower1, aq_upper2, aq_lower2, aq_squeeze, aq_long, aq_short.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    aq_basis:
        Calculation in local variables: mean(close, length)
    aq_upper1:
        Calculation in local variables: aq_basis + inner * _dev
    aq_lower1:
        Calculation in local variables: aq_basis - inner * _dev
    aq_upper2:
        Calculation in local variables: aq_basis + outer * _dev
    aq_lower2:
        Calculation in local variables: aq_basis - outer * _dev
    aq_squeeze:
        Calculation in local variables: (_width < mean(_width, squeeze_length) *
        squeeze_ratio).astype(int)
    aq_long:
        Calculation in local variables: cross_up(close - aq_upper1).astype(int)
    aq_short:
        Calculation in local variables: cross_down(close - aq_lower1).astype(int)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['aq_basis', 'aq_upper1', 'aq_lower1', 'aq_upper2', 'aq_lower2', 'aq_squeeze', 'aq_long', 'aq_short']] = bta.aegis_quantum_volatility_band(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.aegis_quantum_volatility_band(length=23, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.aegis_quantum_volatility_band(df['close'])
    feature = result['aq_basis']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("aegis_quantum_volatility_band", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(aegis_quantum_volatility_band)


if __name__ == "__main__":
    test()
