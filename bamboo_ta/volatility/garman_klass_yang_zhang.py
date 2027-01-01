"""Garman Klass Yang Zhang for closed candles."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import positive_log, ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import rescale
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def garman_klass_yang_zhang(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 14,
    normalize: bool = False,
    pine_variant: bool = False,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Estimate per-bar volatility including overnight movement. Keep the optional archive calculation separate because it mixes price units and log returns."""
    positive(length=length)
    if not isinstance(normalize, bool):
        raise ValueError("normalize must be a boolean")
    if not isinstance(pine_variant, bool):
        raise ValueError("pine_variant must be a boolean")
    if any(
        verify_series(series, 1) is None
        for series in (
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
    # Default variance averages log(open/previous close) squared plus half squared log range minus (2 ln 2 - 1) times squared log body.
    range_term = 0.5 * positive_log(ratio(high, low)) ** 2
    weight = 2 * np.log(2) - 1
    if pine_variant:
        # Pair earlier candles with the next observed close without reading any future row.
        variance = mean(range_term, length) + (open_ - close) ** 2 / length
        if length > 1:
            prior = (open_.shift() - close) ** 2 - weight * close.diff() ** 2
            variance += prior.rolling(length - 1).sum() / length
    else:
        variance = mean(
            range_term
            + positive_log(ratio(open_, close.shift())) ** 2
            - weight * positive_log(ratio(close, open_)) ** 2,
            length,
        )
    raw = np.sqrt(variance.where(variance >= 0))
    values = (rescale(raw, length) if normalize else raw,)
    result = pd.DataFrame(dict(zip(["gkyz_volatility"], values, strict=True)), index=open_.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


garman_klass_yang_zhang.__doc__ = """
Name:
    Garman Klass Yang Zhang

Description:
    Estimate per-bar volatility including overnight movement. Keep the optional archive
    calculation separate because it mixes price units and log returns.

Sources:
    Garman-Klass-Yang-Zhang Volatility Estimator by Firedrops, Pine v5, revision 220952 (MPL-2.0).
    https://www.tradingview.com/script/kTcoVSiN-Garman-Klass-Yang-Zhang-Volatility-Estimator/

Formula:
    Default variance averages log(open/previous close) squared plus half squared log range
    minus (2 ln 2 - 1) times squared log body. The archive uses raw differences to the next
    close inside the completed window and the current body at its endpoint. Requires length
    plus one bars by default, length for the variant.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    Read warm-up behavior in Formula.
    Preserve initial missing values for comparisons.

Interpretation:
    Square root of mean variance or trailing min-max score. Negative variance is undefined.
    Compare consecutive valid observations.

Parameters:
    - open_ (pd.Series): Aligned candle open values.
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Primary observation window or period. Default is 14.
    - normalize (bool): Rescale to the trailing range. Default is False.
    - pine_variant (bool): Use the archived mixed-unit expression instead of log returns. Default is False.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns gkyz_volatility. Empty input returns None. A prefix adds prefix_
    before each column.

Column meaning + practical usage:
    gkyz_volatility:
        Square root of mean variance or trailing min-max score. Negative variance is undefined.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['gkyz_volatility']] = bta.garman_klass_yang_zhang(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.garman_klass_yang_zhang(df['open'], df['high'], df['low'], df['close'])
    feature = result['gkyz_volatility']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.garman_klass_yang_zhang(pine_variant=True, length=10, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("garman_klass_yang_zhang", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(garman_klass_yang_zhang)


if __name__ == "__main__":
    test()
