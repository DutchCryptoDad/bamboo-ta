"""Closed-bar spectral entropy."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def spectral_entropy(
    close: pd.Series,
    length: int = 32,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Shannon entropy of normalized non-DC real FFT power divided by log bin count."""
    length = core.count(length, 4)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(close, length, lambda a: core.spectrum(a, "entropy"))
    offset = get_offset(offset)
    result = core.output(result, close.index, "spectral_entropy", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


spectral_entropy.__doc__ = """
Name:
    Spectral Entropy

Description:
    Shannon entropy of normalized non-DC real FFT power divided by log bin count.

Sources:
    Discrete spectral analysis and finite-sample information measures.

Formula:
    For p proportional to squared magnitudes of nonzero real FFT frequency bins, return -sum(p
    log p)/log(bin count). Flat input is undefined.

Availability:
    The first complete window ends at bar 32 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Near one indicates flat power across bins.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 4. Default is 32.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: spectral_entropy on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    spectral_entropy:
        Near one indicates flat power across bins.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.spectral_entropy(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.spectral_entropy(length=34, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("spectral_entropy", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Short windows can exhibit spurious structure. Compare with surrogate series.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(spectral_entropy)


if __name__ == "__main__":
    test()
