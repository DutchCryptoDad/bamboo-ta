"""Closed-bar spectral centroid."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def spectral_centroid(
    close: pd.Series,
    length: int = 32,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Power-weighted mean frequency of positive real FFT bins."""
    length = core.count(length, 4)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(close, length, lambda a: core.spectrum(a, "centroid"))
    offset = get_offset(offset)
    result = core.output(result, close.index, "spectral_centroid", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


spectral_centroid.__doc__ = """
Name:
    Spectral Centroid

Description:
    Power-weighted mean frequency of positive real FFT bins.

Sources:
    Discrete spectral analysis and finite-sample information measures.

Formula:
    Sum(f times power) / sum(power) over positive real FFT frequencies f in cycles per bar.

Availability:
    The first complete window ends at bar 32 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Frequency in cycles per bar.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 4. Default is 32.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: spectral_centroid on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    spectral_centroid:
        Frequency in cycles per bar.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.spectral_centroid(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.spectral_centroid(length=34, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("spectral_centroid", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Short windows can exhibit spurious structure. Compare with surrogate series.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(spectral_centroid)


if __name__ == "__main__":
    test()
