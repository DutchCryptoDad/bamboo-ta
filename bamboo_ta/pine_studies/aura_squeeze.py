"""Aura squeeze on closed candles."""

import pandas as pd

from bamboo_ta._chart_windows import true_span
from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_stats import ema as seeded_ema
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.pine_studies._windows import prior
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def aura_squeeze(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 20,
    multiplier: float = 2.0,
    factor: float = 1.5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Detect compression and release when the Bollinger width moves inside or outside an exponential true-range envelope. Both share an EMA center."""
    positive(length=length)
    bounded(multiplier, 0)
    bounded(factor, 0)
    if any(
        verify_series(s, 1) is None
        for s in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    basis = seeded_ema(close, length)
    bb_width = multiplier * deviation(close, length)
    kc_width = factor * seeded_ema(true_span(high, low, close), length)
    squeeze = bb_width < kc_width
    release = prior(squeeze) & ~squeeze
    table = pd.DataFrame(
        {
            "aura_squeeze_basis": basis,
            "aura_squeeze_bb_width": bb_width,
            "aura_squeeze_kc_width": kc_width,
            "aura_squeeze_squeeze": squeeze.astype(int),
            "aura_squeeze_release": release.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


aura_squeeze.__doc__ = """
Name:
    Aura Squeeze

Description:
    Detect compression and release when the Bollinger width moves inside or outside an
    exponential true-range envelope. Both share an EMA center.

Sources:
    Aura Squeeze Projections [Pineify] by Pineify, Pine v6, revision 204693 (MPL-2.0).
    https://www.tradingview.com/script/WHztomIw/

Formula:
    basis = seeded_ema(close, length)
    bb_width = multiplier * deviation(close, length)
    kc_width = factor * seeded_ema(true_span(high, low, close), length)
    squeeze = bb_width < kc_width
    release = prior(squeeze) & ~squeeze

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    basis=19, bb_width=19, kc_width=19.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Detect compression and release when the Bollinger width moves inside or outside an
    exponential true-range envelope. Both share an EMA center.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 20.
    - multiplier (float): Nonnegative width or threshold multiplier. Default is 2.0.
    - factor (float): Nonnegative factor. Default is 1.5.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns aura_squeeze_basis, aura_squeeze_bb_width, aura_squeeze_kc_width, aura_squeeze_squeeze, aura_squeeze_release.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    aura_squeeze_basis:
        Current value of seeded_ema(close, length).
    aura_squeeze_bb_width:
        Current value of multiplier * deviation(close, length).
    aura_squeeze_kc_width:
        Current value of factor * seeded_ema(true_span(high, low, close), length).
    aura_squeeze_squeeze:
        1 when true, otherwise 0. bb_width < kc_width.
    aura_squeeze_release:
        1 when true, otherwise 0. prior(squeeze) & ~squeeze.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['aura_squeeze_basis', 'aura_squeeze_bb_width', 'aura_squeeze_kc_width', 'aura_squeeze_squeeze', 'aura_squeeze_release']] = bta.aura_squeeze(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.aura_squeeze(length=21, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("aura_squeeze", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(aura_squeeze)


if __name__ == "__main__":
    test()
