"""Closed-bar quantile regression channel."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def quantile_regression_channel(
    close: pd.Series,
    length: int = 20,
    quantile: float = 0.9,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Endpoint of a linear quantile regression minimizing asymmetric absolute loss."""
    length = core.count(length, 2)
    core.number(quantile, "quantile", True)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(close, length, lambda a: core.quantile_fit(a, quantile))
    offset = get_offset(offset)
    result = core.output(result, close.index, "quantile_regression_channel", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


quantile_regression_channel.__doc__ = """
Name:
    Quantile Regression Channel

Description:
    Endpoint of a linear quantile regression minimizing asymmetric absolute loss.

Sources:
    Koenker and Bassett linear quantile regression.

Formula:
    Fit y = a + b t minimizing sum(max(q e, (q-1) e)) where e is the price residual and q =
    quantile. Return a + b (length - 1) with t starting at zero.

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Use separate low and high quantiles to form a channel.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - quantile (float): Target conditional quantile in (0,1). Default is 0.9.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: quantile_regression_channel on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    quantile_regression_channel:
        Use separate low and high quantiles to form a channel.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.quantile_regression_channel(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.quantile_regression_channel(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("quantile_regression_channel", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The independent variable advances one unit per candle.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(quantile_regression_channel)


if __name__ == "__main__":
    test()
