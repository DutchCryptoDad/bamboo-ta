"""Williams Pro Go for closed candles."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def williams_pro_go(
    open_: pd.Series,
    close: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Separate movement after the open from movement between candles."""
    positive(length=length)
    if any(
        verify_series(series, 1) is None
        for series in (
            open_,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    close = close.astype(float)
    # Average close minus open and open minus prior close over complete windows.
    values = mean(close - open_, length), mean(open_ - close.shift(), length)
    result = pd.DataFrame(
        dict(zip(["progo_intrabar", "progo_gap"], values, strict=True)), index=open_.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


williams_pro_go.__doc__ = """
Name:
    Williams Pro Go

Description:
    Separate movement after the open from movement between candles.

Sources:
    William's ProGo indicator by BillionaireLau, Pine v4, revision 188678 (MPL-2.0).
    https://www.tradingview.com/script/ISkKvK49-William-s-ProGo-indicator/

Formula:
    Average close minus open and open minus prior close over complete windows. The gap series
    needs one extra bar.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    Read warm-up behavior in Formula.
    Preserve initial missing values for comparisons.

Interpretation:
    Mean candle body. Compare consecutive valid observations.

Parameters:
    - open_ (pd.Series): Aligned candle open values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Primary observation window or period. Default is 14.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns progo_intrabar, progo_gap. Empty input returns None. A prefix adds
    prefix_ before each column.

Column meaning + practical usage:
    progo_intrabar:
        Mean candle body.
    progo_gap:
        Mean overnight or interbar gap.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['progo_intrabar', 'progo_gap']] = bta.williams_pro_go(df['open'], df['close'])

    # Method 2: Inspect one output
    result = bta.williams_pro_go(df['open'], df['close'])
    feature = result['progo_intrabar']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.williams_pro_go(length=16, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("williams_pro_go", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(williams_pro_go)


if __name__ == "__main__":
    test()
