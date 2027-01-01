"""Closed-candle Intrabar Excursions calculation."""

import pandas as pd

from bamboo_ta._chart_windows import choose
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def intrabar_excursions(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    threshold: int = 5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Measure positive high and negative low excursions from the prior settlement in percent."""
    positive(threshold=threshold)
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
    prior = close.shift()
    rise = choose(high > prior, 100 * ratio(high - prior, prior), 0)
    drop = choose(low < prior, 100 * ratio(low - prior, prior), 0)
    surge = rise >= threshold
    decline = drop <= -threshold
    result = pd.DataFrame(
        {
            "iex_rise": rise,
            "iex_drop": drop,
            "iex_surge": surge.astype(int),
            "iex_decline": decline.astype(int),
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


intrabar_excursions.__doc__ = """
Name:
    Intrabar Excursions

Description:
    Measure positive high and negative low excursions from the prior settlement in percent.

Sources:
    Volatility & Big Market Moves by nilstrades_, Pine v6, revision 179561 (MPL-2.0).
    https://www.tradingview.com/script/AYiwnhum/

Formula:
    prior = close.shift()
    rise = choose(high > prior, 100 * ratio(high - prior, prior), 0)
    drop = choose(low < prior, 100 * ratio(low - prior, prior), 0)
    surge = rise >= threshold
    decline = drop <= -threshold

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: iex_rise=0, iex_drop=0, iex_surge=0, iex_decline=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Measure positive high and negative low excursions from the prior settlement in percent.
    Read the current row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - threshold (int): Percentage threshold. Default is 5.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns iex_rise, iex_drop, iex_surge, iex_decline.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    iex_rise:
        Value of rise on the current candle.
    iex_drop:
        Value of drop on the current candle.
    iex_surge:
        Event flag for surge (1 when true, otherwise 0).
    iex_decline:
        Event flag for decline (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['iex_rise', 'iex_drop', 'iex_surge', 'iex_decline']] = bta.intrabar_excursions(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.intrabar_excursions(threshold=6, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("intrabar_excursions", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(intrabar_excursions)


if __name__ == "__main__":
    test()
