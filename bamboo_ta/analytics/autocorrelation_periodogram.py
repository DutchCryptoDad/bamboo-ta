"""Closed-bar autocorrelation periodogram."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def autocorrelation_periodogram(
    close: pd.Series,
    length: int = 32,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Match autocovariances through lag n/2 to complex sinusoids with integer periods from three through n/2."""
    length = core.count(length, 6)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(close, length, core.acf_period)
    offset = get_offset(offset)
    result = core.output(result, close.index, "autocorrelation_periodogram", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


autocorrelation_periodogram.__doc__ = """
Name:
    Autocorrelation Periodogram

Description:
    Match autocovariances through lag n/2 to complex sinusoids with integer periods from three
    through n/2.

Sources:
    Discrete spectral analysis and finite-sample information measures.

Formula:
    For each integer period P from three through floor(n/2), project unnormalized
    autocovariances for lags k=1,...,floor(n/2) on exp(2 pi i k/P). Return the period
    maximizing the squared magnitude.

Availability:
    The first complete window ends at bar 32 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Period in bars with the largest squared projection.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 6. Default is 32.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: autocorrelation_periodogram on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    autocorrelation_periodogram:
        Period in bars with the largest squared projection.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.autocorrelation_periodogram(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.autocorrelation_periodogram(length=34, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("autocorrelation_periodogram", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Short windows can exhibit spurious structure. Compare with surrogate series.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(autocorrelation_periodogram)


if __name__ == "__main__":
    test()
