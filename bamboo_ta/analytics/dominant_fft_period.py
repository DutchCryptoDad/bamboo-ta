"""Closed-bar dominant fft period."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def dominant_fft_period(
    close: pd.Series,
    length: int = 32,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Reciprocal of the strongest non-DC FFT frequency."""
    length = core.count(length, 4)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(close, length, lambda a: core.spectrum(a, "period"))
    offset = get_offset(offset)
    result = core.output(result, close.index, "dominant_fft_period", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


dominant_fft_period.__doc__ = """
Name:
    Dominant FFT Period

Description:
    Reciprocal of the strongest non-DC FFT frequency.

Sources:
    Discrete spectral analysis and finite-sample information measures.

Formula:
    Select the smallest frequency with maximum positive-frequency FFT power. Return its
    reciprocal. Flat input has no period.

Availability:
    The first complete window ends at bar 32 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Read the dominant period in bars. Ties favor longer cycles.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 4. Default is 32.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: dominant_fft_period on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    dominant_fft_period:
        Read the dominant period in bars. Ties favor longer cycles.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.dominant_fft_period(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.dominant_fft_period(length=34, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("dominant_fft_period", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Short windows can exhibit spurious structure. Compare with surrogate series.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(dominant_fft_period)


if __name__ == "__main__":
    test()
