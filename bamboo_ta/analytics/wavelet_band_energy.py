"""Closed-bar wavelet band energy."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def wavelet_band_energy(
    close: pd.Series,
    length: int = 32,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Sum of squared first-level Haar detail coefficients from adjacent pairs, dropping an unmatched oldest bar."""
    length = core.count(length, 4)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(
        close,
        length,
        lambda a: (
            np.sum(
                np.diff(a[:, -2 * (length // 2) :].reshape(len(a), -1, 2), axis=2) ** 2, axis=(1, 2)
            )
            / 2
        ),
    )
    offset = get_offset(offset)
    result = core.output(result, close.index, "wavelet_band_energy", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


wavelet_band_energy.__doc__ = """
Name:
    Wavelet Band Energy

Description:
    Sum of squared first-level Haar detail coefficients from adjacent pairs, dropping an
    unmatched oldest bar.

Sources:
    Discrete spectral analysis and finite-sample information measures.

Formula:
    result = windows(close, length, lambda a: np.sum(np.diff(a[:, -2 * (length // 2):].reshape(len(a), -1, 2), axis=2) ** 2, axis=(1, 2)) / 2)

Availability:
    The first complete window ends at bar 32 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Fast fluctuation energy in squared price units.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 4. Default is 32.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: wavelet_band_energy on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    wavelet_band_energy:
        Fast fluctuation energy in squared price units.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.wavelet_band_energy(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.wavelet_band_energy(length=34, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("wavelet_band_energy", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Short windows can exhibit spurious structure. Compare with surrogate series.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(wavelet_band_energy)


if __name__ == "__main__":
    test()
