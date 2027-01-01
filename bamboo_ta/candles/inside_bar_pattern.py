"""Bamboo TA calculations for inside bar pattern."""

# -*- coding: utf-8 -*-
import pandas as pd
from bamboo_ta.utils import get_offset, verify_series, resolve_fillna, apply_offset_and_fill


def inside_bar_pattern(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    asbool: bool = False,
    scalar: float = 100,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Candle Type: Inside Bar."""
    open_ = verify_series(open_, 2)
    high = verify_series(high, 2)
    low = verify_series(low, 2)
    close = verify_series(close, 2)
    offset = get_offset(offset)

    if open_ is None or high is None or low is None or close is None:
        return None

    # Inside bar: current high < previous high AND current low > previous low
    inside = (high.diff() < 0) & (low.diff() > 0)

    if not asbool:
        # Match pandas-ta: multiply by scalar (default 100)
        inside = scalar * inside.astype(int)

    inside.name = f"{prefix}CDL_INSIDE"

    fill_value = resolve_fillna(fillna)
    return apply_offset_and_fill(inside, offset=offset, fillna=fill_value)


inside_bar_pattern.__doc__ = """
Name:
    Candle Type: Inside Bar

Description:
    An Inside Bar is a price bar whose entire range (high to low) is
    contained within the high-low range of the immediately preceding bar.
    The current bar's high ≤ previous bar's high, and its low ≥ previous
    bar's low.  Inside bars represent market consolidation or indecision
    and often precede significant directional moves as price compresses.

More info:
    https://www.tradingview.com/script/IyIGN1WO-Inside-Bar/

Formula:
    is_inside_bar = (high <= high[t-1]) AND (low >= low[t-1])

Sources:
    Bamboo TA implementation in bamboo_ta.candles.inside_bar_pattern. See Description and More
    info for background and references.

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in CDL_INSIDE between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - open_ (pd.Series): Open prices.
    - high (pd.Series): High prices.
    - low (pd.Series): Low prices.
    - close (pd.Series): Close prices.
    - asbool (bool): When True, returns True/False.  When False, returns
      scalar (default 100) or 0. Default is False.
    - scalar (float): Multiplier for integer output. Default is 100.
    - offset (int): How many periods to offset the result. Default is 0.
    - fillna (bool | float | str | None): Value to fill NaN. Default is None.
    - prefix (str): Prefix for column names. Default is "".

Returns:
    pd.Series: Series named ``CDL_INSIDE_BAR``.
        - asbool=False: 100 (or scalar) for inside bars, 0 otherwise.
        - asbool=True:  True for inside bars, False otherwise.

Column meaning + practical usage:
    CDL_INSIDE_BAR:
        Marks bars where price consolidated within the prior bar's range.
        Trade the breakout in the direction of the prior trend when an
        inside bar appears after a strong directional move.
        Avoid trading inside bars in ranging / choppy markets.

Examples:
    # -----------------------------------------------------------------------
    # Setup — load OHLCV data
    # -----------------------------------------------------------------------
    import bamboo_ta as bta
    import numpy as np
    import pandas as pd

    # Self-contained sample OHLC data; replace it with your market data.
    index = pd.date_range('2025-01-01', periods=120, freq='D')
    close = pd.Series(100 + np.linspace(0, 12, 120) + np.sin(np.arange(120)), index=index)
    df = pd.DataFrame({
        'open': close.shift(1).fillna(close.iloc[0]),
        'high': close + 1.0,
        'low': close - 1.0,
        'close': close,
    })

    # -----------------------------------------------------------------------
    # Method 1 — Integer output (default), direct assignment
    # -----------------------------------------------------------------------
    # Returns 100 on inside-bar rows, 0 on all other rows.
    df['inside_bar'] = bta.inside_bar_pattern(
        df['open'], df['high'], df['low'], df['close']
    )
    # df['inside_bar'] → 100 where inside bar detected, 0 elsewhere

    # -----------------------------------------------------------------------
    # Method 2 — Boolean output: easier for masking / filtering
    # -----------------------------------------------------------------------
    ib = bta.inside_bar_pattern(
        df['open'], df['high'], df['low'], df['close'],
        asbool=True            # True / False instead of 100 / 0
    )
    print(ib.name)             # 'CDL_INSIDE_BAR_bool' (or similar)
    print(ib.sum())            # total number of inside bars in the dataset
    print(ib[ib].index)        # index labels where inside bars were found

    df['is_inside_bar'] = ib

    # -----------------------------------------------------------------------
    # Method 3 — join() for a clean, index-aligned merge
    # -----------------------------------------------------------------------
    df = df.join(
        bta.inside_bar_pattern(
            df['open'], df['high'], df['low'], df['close']
        ).rename('inside_bar_joined')
    )

    # -----------------------------------------------------------------------
    # Method 4 — DataFrame accessor (.bta)
    # -----------------------------------------------------------------------
    accessor_result = df.bta.inside_bar_pattern(asbool=False)
    # Reads OHLC from df automatically; adds CDL_INSIDE_BAR to df in-place.

    # -----------------------------------------------------------------------
    # Practical usage — inside bar breakout setup
    # -----------------------------------------------------------------------
    df['inside_bar'] = bta.inside_bar_pattern(
        df['open'], df['high'], df['low'], df['close'], asbool=True
    )

    # The bar AFTER an inside bar is a potential breakout bar.
    # Tag the bar following an inside bar as a watch bar:
    df['post_inside'] = df['inside_bar'].shift(1).fillna(False)

    # Simple breakout: close of watch bar > high of the inside bar:
    df['ib_prev_high'] = df['high'].shift(1)
    df['ib_breakout_bull'] = (
        df['post_inside'] & (df['close'] > df['ib_prev_high'])
    )
    print(df[df['ib_breakout_bull']][['open', 'high', 'low', 'close']].tail(5))

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("inside_bar_pattern", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")
"""


def test():
    """
    Test function for the inside_bar_pattern indicator.
    """
    from bamboo_ta import test_indicator

    test_indicator(globals()["inside_bar_pattern"])


if __name__ == "__main__":
    test()
