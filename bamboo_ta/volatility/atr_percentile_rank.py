"""Independent calculation based on ATR Percentile Rank by Zettt."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def atr_percentile_rank(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    atr_length: int = 10,
    lookback: int = 50,
    ema_length: int = 20,
    extreme: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Rank SMA-seeded Wilder ATR against previous observations."""
    positive(atr_length=atr_length, lookback=lookback, ema_length=ema_length, extreme=extreme)
    # Count previous ATRs at or below current ATR, multiply by 100 / lookback and seed the EMA
    # with the first rank.
    required = max(atr_length, lookback + 1)
    high = verify_series(high, required)
    low = verify_series(low, required)
    close = verify_series(close, required)
    if high is None or low is None or close is None:
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)

    atr = chart_atr(high, low, close, atr_length)
    # Include the current row in the window, exclude it from the count.
    windows = np.lib.stride_tricks.sliding_window_view(atr.to_numpy(), lookback + 1)
    rank = pd.Series(np.nan, index=atr.index)
    block = max(1, 262144 // lookback)
    for begin in range(0, len(windows), block):
        sample = windows[begin : begin + block]
        counts = (sample[:, :-1] <= sample[:, -1:]).sum(axis=1)
        rank.iloc[begin + lookback : begin + lookback + len(sample)] = counts * 100.0 / lookback
    rank = rank.where(atr.notna())
    smooth = rank.ewm(span=ema_length, adjust=False, ignore_na=True).mean()
    result = pd.DataFrame(
        {
            "atr_rank": rank,
            "atr_rank_ema": smooth,
            "atr_rank_low": rank.where(rank < extreme),
            "atr_rank_high": rank.where(rank > 100 - extreme),
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


atr_percentile_rank.__doc__ = """
Name:
    ATR Percentile Rank

Description:
    Rank SMA-seeded Wilder ATR against previous observations. First rank on candle 51 by default. Missing prior ATRs count in the denominator only.

Sources:
    Zettt, ATR Percentile Rank, Pine Script v5, revision 35369.
    https://github.com/Zettt/pinescripts/blob/f9d809012cdd12cde50c788a79f49cba76bbf533/ATR%20Percentile.pine

Formula:
    Count previous ATRs at or below current ATR, multiply by 100 / lookback and seed the EMA with the first rank.

Availability:
    Leading missing rows on the default reference input: 50
    (atr_rank, atr_rank_ema); 55 (atr_rank_low); 93 (atr_rank_high). A zero flag can precede
    valid inputs. Evaluate signals on closed candles.

Interpretation:
    Read atr_rank alongside atr_rank_ema on the same row. The individual fields are described
    below.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - atr_length (int): Wilder ATR period. Default is 10.
    - lookback (int): Previous candles in the rank denominator. Default is 50.
    - ema_length (int): Rank smoothing period. Default is 20.
    - extreme (int): Positive distance from each extreme. Default is 10.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns atr_rank, atr_rank_ema, atr_rank_low, atr_rank_high.
    Returns None for fewer than max(atr_length, lookback + 1) rows.

Column meaning + practical usage:
    atr_rank:
        ATR percentile including ties.
    atr_rank_ema:
        Calculation in local variables: rank.ewm(span=ema_length, adjust=False,
        ignore_na=True).mean()
    atr_rank_low:
        Calculation in local variables: rank.where(rank < extreme)
    atr_rank_high:
        Calculation in local variables: rank.where(rank > 100 - extreme)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct multi-column assignment
    columns = ['atr_rank', 'atr_rank_ema', 'atr_rank_low', 'atr_rank_high']
    df[columns] = bta.atr_percentile_rank(df['high'], df['low'], df['close'])

    # Method 2: Join with distinct labels
    result = bta.atr_percentile_rank(df['high'], df['low'], df['close'])
    df = df.join(result.add_prefix("study_"))

    # Method 3: Access the first output with an alternate window
    fast = df.bta.atr_percentile_rank(atr_length=7, prefix='fast', lookahead=False)
    df['fast_value'] = fast['fast_atr_rank']

    # Method 4: Select an individual output
    result = bta.atr_percentile_rank(df['high'], df['low'], df['close'])
    feature = result['atr_rank']

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("atr_percentile_rank", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Each value uses only information available at candle close.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(atr_percentile_rank)


if __name__ == "__main__":
    test()
