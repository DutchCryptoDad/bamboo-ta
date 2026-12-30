"""Closed-candle ADX Divergence Gap Monitor calculations."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta._trailing import ema
from bamboo_ta._wilder import seeded_rma
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def adx_divergence_gap_monitor(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 14,
    smooth: int = 10,
    threshold: float = 30.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Detect jumps in directional movement and asymmetric ADX separation."""
    positive(length=length)
    positive(smooth=smooth)
    bounded(threshold, 0)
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
    a = high.diff()
    b = -low.diff()
    span = seeded_rma(np.maximum(high, close.shift()) - np.minimum(low, close.shift()), length)
    p = ratio(100 * seeded_rma(a.where((a > b) & (a > 0), 0.0), length), span)
    m = ratio(100 * seeded_rma(b.where((b > a) & (b > 0), 0.0), length), span)
    adx = seeded_rma(ratio(100 * (p - m).abs(), p + m), length)
    delta = np.maximum(p.diff(), m.diff())
    wide = adx - ema(adx, smooth) > 5
    values = (
        adx,
        p,
        m,
        (delta > threshold) | ((adx.shift() < 14) & (delta > 15)),
        wide & (adx - p >= 20) & (p < 14) & (m.diff() > 0),
        wide & (adx - m >= 25) & (m < 14) & (p.diff() > 0),
    )
    result = pd.DataFrame(
        dict(
            zip(
                ["adgm_adx", "adgm_plus", "adgm_minus", "adgm_gap", "adgm_low", "adgm_high"],
                values,
                strict=True,
            )
        ),
        index=high.index,
    )
    for label in ["adgm_gap", "adgm_low", "adgm_high"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


adx_divergence_gap_monitor.__doc__ = """
Name:
    ADX Divergence Gap Monitor

Description:
    Detect jumps in directional movement and asymmetric ADX separation.

Sources:
    ADX Divergence and Gap Monitor [theUltimator5] by TheUltimator5, Pine v6, revision 191403 (MPL-2.0).
    https://www.tradingview.com/script/Ks7Ymbda-ADX-Divergence-and-Gap-Monitor-theUltimator5/

Formula:
    Seed directional changes with zero and omit the first true range. Wilder smooth
    directional movement, true range and DX. A gap requires a directional gain over threshold
    or over 15 when prior ADX is below 14. Test the original asymmetric separation thresholds
    on closed bars.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    ADX after two Wilder windows. Compare consecutive valid observations.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Main lookback in bars. Default is 14.
    - smooth (int): Smoothing window. Default is 10.
    - threshold (float): Non-negative signal boundary. Default is 30.0.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns adgm_adx, adgm_plus, adgm_minus, adgm_gap, adgm_low, adgm_high.
    Empty input returns None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    adgm_adx:
        ADX after two Wilder windows.
    adgm_plus:
        Positive directional index.
    adgm_minus:
        Negative directional index.
    adgm_gap:
        Sudden acceleration.
    adgm_low:
        Weak plus DI during rising minus DI.
    adgm_high:
        Weak minus DI during rising plus DI.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['adgm_adx', 'adgm_plus', 'adgm_minus', 'adgm_gap', 'adgm_low', 'adgm_high']] = bta.adx_divergence_gap_monitor(df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.adx_divergence_gap_monitor(df['high'], df['low'], df['close'])
    feature = result['adgm_adx']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.adx_divergence_gap_monitor(length=16, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("adx_divergence_gap_monitor", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(adx_divergence_gap_monitor)


if __name__ == "__main__":
    test()
