"""Closed-candle Williams Fractal Trailing Stops calculations."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def williams_fractal_trailing_stops(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    depth: int = 2,
    buffer: float = 0.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Follow confirmed Williams extremes and reset protection on closing-price flips."""
    positive(depth=depth)
    bounded(buffer, 0)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    bounded(buffer, 0, 20)
    peak = high.shift(depth) >= high.rolling(2 * depth + 1).max()
    pit = low.shift(depth) <= low.rolling(2 * depth + 1).min()
    a = b = x = y = bottom = top = np.nan
    buy = sell = True
    prev_peak = prev_pit = False
    rows = []
    for i, (h, low_price_value, c) in enumerate(zip(high, low, close)):
        ph = peak.iat[i] and not prev_peak
        pl = pit.iat[i] and not prev_pit
        prev_peak, prev_pit = ph, pl
        if ph:
            y = top = high.iat[i - depth] * (1 + buffer / 100)
        if pl:
            x = bottom = low.iat[i - depth] * (1 - buffer / 100)
        bottom = min(low_price_value * (1 - buffer / 100), bottom)
        top = max(h * (1 + buffer / 100), top)
        a = max(x, a)
        b = min(y, b)
        up = sell and c > b
        down = buy and c < a
        if up and down:
            up = False
        if up:
            if not buy:
                a = bottom
            buy, sell = True, False
        if down:
            if not sell:
                b = top
            buy, sell = False, True
        rows.append((a if buy else np.nan, b if sell else np.nan, up, down))
    values = tuple(zip(*rows))
    result = pd.DataFrame(
        dict(zip(["wfts_long", "wfts_short", "wfts_bull", "wfts_bear"], values, strict=True)),
        index=high.index,
    )
    for label in ["wfts_bull", "wfts_bear"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


williams_fractal_trailing_stops.__doc__ = """
Name:
    Williams Fractal Trailing Stops

Description:
    Follow confirmed Williams extremes and reset protection on closing-price flips.

Sources:
    Williams Fractal Trailing Stops by SimpleCryptoLife, Pine v4, revision 189943 (MPL-2.0).
    https://www.tradingview.com/script/JZXkmCi2-Williams-Fractal-Trailing-Stops/

Formula:
    Confirm symmetric extremes with ties after depth bars. Suppress consecutive confirmations
    of the same kind. Keep both sides active initially. Tighten stops and switch on a close
    beyond a trail, resetting the new side from its latest pivot through the flip. Buffer is a
    percentage.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Active long protective level. Compare consecutive valid observations.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - depth (int): Pivot depth in bars. Default is 2.
    - buffer (float): Buffer period. Default is 0.0.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns wfts_long, wfts_short, wfts_bull, wfts_bear. Empty input returns
    None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    wfts_long:
        Active long protective level.
    wfts_short:
        Active short protective level.
    wfts_bull:
        Flip to long.
    wfts_bear:
        Flip to short.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['wfts_long', 'wfts_short', 'wfts_bull', 'wfts_bear']] = bta.williams_fractal_trailing_stops(df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.williams_fractal_trailing_stops(df['high'], df['low'], df['close'])
    feature = result['wfts_long']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.williams_fractal_trailing_stops(depth=4, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("williams_fractal_trailing_stops", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(williams_fractal_trailing_stops)


if __name__ == "__main__":
    test()
