"""Harkat momentum on closed candles."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import ema, lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def harkat_momentum(
    high: pd.Series,
    low: pd.Series,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Average relative smoothed range against two historical midpoint samples and the prior range as a percentage of the prior midpoint."""
    positive(length=length)
    if any(
        verify_series(s, 1) is None
        for s in (
            high,
            low,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    price = (high + low) / 2
    span = high - low
    slow = 100 * ratio(ema(span, length), (lag(price) + lag(price, length)) / 2)
    quick = 100 * ratio(lag(span), lag(price))
    score = (slow + quick) / 2
    table = pd.DataFrame(
        {
            "harkat_momentum_slow": slow,
            "harkat_momentum_quick": quick,
            "harkat_momentum_score": score,
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


harkat_momentum.__doc__ = """
Name:
    Harkat Momentum

Description:
    Average relative smoothed range against two historical midpoint samples and the
    prior range as a percentage of the prior midpoint.

Sources:
    HARKAT momentom by kkaa562, Pine v5, revision 3615 (MPL-2.0).
    https://www.tradingview.com/script/ABVSMKxc-HARKAT-momentom/

Formula:
    price = (high + low) / 2
    span = high - low
    slow = 100 * ratio(ema(span, length), (lag(price) + lag(price, length)) / 2)
    quick = 100 * ratio(lag(span), lag(price))
    score = (slow + quick) / 2

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    slow=10, quick=1, score=10.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Average relative smoothed range against two historical midpoint samples and the
    prior range as a percentage of the prior midpoint.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Positive integer. Default is 10.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns harkat_momentum_slow, harkat_momentum_quick, harkat_momentum_score.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    harkat_momentum_slow:
        Current value of 100 * ratio(ema(span, length), (lag(price) + lag(price,
        length)) / 2).
    harkat_momentum_quick:
        Current value of 100 * ratio(lag(span), lag(price)).
    harkat_momentum_score:
        Current value of (slow + quick) / 2.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['harkat_momentum_slow', 'harkat_momentum_quick', 'harkat_momentum_score']] = bta.harkat_momentum(df['high'], df['low'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.harkat_momentum(length=11, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("harkat_momentum", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(harkat_momentum)


if __name__ == "__main__":
    test()
