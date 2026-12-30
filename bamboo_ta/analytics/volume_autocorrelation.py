"""Closed-bar volume autocorrelation."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def volume_autocorrelation(
    volume: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Lag-one Pearson correlation of volumes within the window."""
    length = core.count(length, 3)
    if any(verify_series(value, 1) is None for value in (volume,)):
        return None
    if not core.validate(volume):
        return None
    volume = core.clean(volume)
    result = core.windows(volume, length, lambda a: core.corr(a[:, 1:], a[:, :-1]))
    offset = get_offset(offset)
    result = core.output(result, volume.index, "volume_autocorrelation", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


volume_autocorrelation.__doc__ = """
Name:
    Volume Autocorrelation

Description:
    Lag-one Pearson correlation of volumes within the window.

Sources:
    OHLCV liquidity estimators using bar-level observations.

Formula:
    result = windows(volume, length, lambda a: corr(a[:, 1:], a[:, :-1]))

Availability:
    Requires 20 valid observations by default. Read at the current close. Undefined ratios
    remain missing before optional filling.

Interpretation:
    Positive for persistent high and low activity.

Parameters:
    - volume (pd.Series): Traded quantity.
    - length (int): Trailing bars. Minimum 3. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: volume_autocorrelation on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    volume_autocorrelation:
        Positive for persistent high and low activity.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.volume_autocorrelation(df['volume'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.volume_autocorrelation(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_autocorrelation", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Prices and reported volumes are proxies for execution conditions.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_autocorrelation)


if __name__ == "__main__":
    test()
