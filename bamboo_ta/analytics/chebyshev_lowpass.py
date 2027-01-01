"""Closed-bar chebyshev lowpass."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def chebyshev_lowpass(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Second-order Chebyshev I low pass with 0.5 dB ripple and cutoff one cycle per length."""
    length = core.count(length, 3)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.lowpass(close, length, "cheby")
    offset = get_offset(offset)
    result = core.output(result, close.index, "chebyshev_lowpass", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


chebyshev_lowpass.__doc__ = """
Name:
    Chebyshev Lowpass

Description:
    Second-order Chebyshev I low pass with 0.5 dB ripple and cutoff one cycle per length.

Sources:
    Discrete-time causal filtering and state-space recursions.

Formula:
    result = lowpass(close, length, 'cheby')

Availability:
    Steady-state initialization at first finite input and after gaps. Read at the current
    close. Undefined ratios remain missing before optional filling.

Interpretation:
    Filtered price in original units.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Smoothing span or filter period in bars. Minimum 3. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: chebyshev_lowpass on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    chebyshev_lowpass:
        Filtered price in original units.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.chebyshev_lowpass(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.chebyshev_lowpass(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("chebyshev_lowpass", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Initialization matters. Preserve identical input history for replay.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(chebyshev_lowpass)


if __name__ == "__main__":
    test()
