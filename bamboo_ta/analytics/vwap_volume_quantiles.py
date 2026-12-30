"""Closed-bar vwap volume quantiles."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def vwap_volume_quantiles(
    close: pd.Series,
    volume: pd.Series,
    length: int = 20,
    quantile: float = 0.5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Smallest closing price reaching the chosen cumulative volume fraction after ascending sort."""
    length = core.count(length, 2)
    core.number(quantile, "quantile", True)
    if any(
        verify_series(value, 1) is None
        for value in (
            close,
            volume,
        )
    ):
        return None
    if not core.validate(close, volume):
        return None
    close = core.clean(close)
    volume = core.clean(volume)
    result = core.quantile_price(close, volume, length, quantile)
    offset = get_offset(offset)
    result = core.output(result, close.index, "vwap_volume_quantiles", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


vwap_volume_quantiles.__doc__ = """
Name:
    VWAP Volume Quantiles

Description:
    Smallest closing price reaching the chosen cumulative volume fraction after ascending
    sort.

Sources:
    Empirical volume-weighted price distribution using close as the bar price.

Formula:
    result = quantile_price(close, volume, length, quantile)

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    A weighted median at the default setting.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - volume (pd.Series): Traded quantity.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - quantile (float): Fraction of traded volume in (0,1). Default is 0.5.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: vwap_volume_quantiles on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    vwap_volume_quantiles:
        A weighted median at the default setting.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.vwap_volume_quantiles(df['close'], df['volume'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.vwap_volume_quantiles(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("vwap_volume_quantiles", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Closing-price allocation approximates trade-level volume profiles.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(vwap_volume_quantiles)


if __name__ == "__main__":
    test()
