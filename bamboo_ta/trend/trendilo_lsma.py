"""Trendilo LSMA for closed candles."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import hull as hma
from bamboo_ta._pine_stats import weighted
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def trendilo_lsma(
    high: pd.Series,
    low: pd.Series,
    length: int = 25,
    smooth: int = 5,
    hull: int = 50,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Track the slope of a composite regression and Hull line."""
    positive(length=length, smooth=smooth, hull=hull)
    if any(
        verify_series(series, 1) is None
        for series in (
            high,
            low,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    # Smooth median price with an EMA.
    positive(length=length - 1)
    price = ema((high + low) / 2, smooth)
    endpoint = 3 * weighted(price, length) - 2 * mean(price, length)
    line = (endpoint + hma(price, hull)) / 2
    values = line, line.diff()
    result = pd.DataFrame(
        dict(zip(["tls_line", "tls_change"], values, strict=True)), index=high.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


trendilo_lsma.__doc__ = """
Name:
    Trendilo LSMA

Description:
    Track the slope of a composite regression and Hull line.

Sources:
    Trendilo LSMA by dudeowns, Pine v5, revision 206244 (MPL-2.0).
    https://www.tradingview.com/script/Xb4BQ8GS-Trendilo-LSMA-Band-Example/

Formula:
    Smooth median price with an EMA. Average the trailing regression endpoint and Hull average
    once both exist, then take one difference.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    EMAs start at the first valid observation. Read warm-up behavior in Formula.
    Preserve initial missing values for comparisons.

Interpretation:
    Composite trend line. Compare consecutive valid observations.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - length (int): Primary observation window or period. Default is 25.
    - smooth (int): Smoothing period. Default is 5.
    - hull (int): Hull period. Default is 50.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns tls_line, tls_change. Empty input returns None. A prefix adds
    prefix_ before each column.

Column meaning + practical usage:
    tls_line:
        Composite trend line.
    tls_change:
        One-bar slope.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['tls_line', 'tls_change']] = bta.trendilo_lsma(df['high'], df['low'])

    # Method 2: Inspect one output
    result = bta.trendilo_lsma(df['high'], df['low'])
    feature = result['tls_line']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.trendilo_lsma(length=27, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("trendilo_lsma", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(trendilo_lsma)


if __name__ == "__main__":
    test()
