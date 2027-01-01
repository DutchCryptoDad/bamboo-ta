"""Closed-bar Open Close Trigger calculation."""

import pandas as pd
from bamboo_ta._pine_series import mean, cross_up, cross_down
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def open_close_trigger(
    open_: pd.Series,
    close: pd.Series,
    length: int = 8,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Open Close Trigger."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    close = close.astype(float)
    # Detect crossings between equally smoothed close and open.
    open_mean = mean(open_, length)
    close_mean = mean(close, length)
    values = (
        open_mean,
        close_mean,
        cross_up(close_mean - open_mean),
        cross_down(close_mean - open_mean),
    )
    result = pd.DataFrame(
        dict(zip(["oct_open", "oct_close", "oct_buy", "oct_sell"], values, strict=True)),
        index=open_.index,
    )
    for column in ["oct_buy", "oct_sell"]:
        result[column] = result[column].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


open_close_trigger.__doc__ = """
Name:
    Open Close Trigger

Description:
    Detect crossings between equally smoothed close and open.
    First non-missing values on the default reference path (one-based): oct_open=8, oct_close=8, oct_buy=1, oct_sell=1.

Sources:
    anonymousboy, Pine Script v4, archive 80190, revision 168151 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/0bRJsQq2_8%208%20trigger.pine

Formula:
    Detect crossings between equally smoothed close and open.

Availability:
    Leading missing rows on the default reference input: 7
    (oct_open, oct_close); 0 (oct_buy, oct_sell). A zero flag can precede valid inputs.
    Evaluate signals on closed candles.

Interpretation:
    Buy marks the close mean moving above the open mean. Sell marks the reverse. Neither
    column represents a held position.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 8.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns oct_open, oct_close, oct_buy, oct_sell.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    oct_open:
        Calculation in local variables: mean(open_, length)
    oct_close:
        Calculation in local variables: mean(close, length)
    oct_buy:
        Calculation in local variables: cross_up(close_mean - open_mean)
    oct_sell:
        Calculation in local variables: cross_down(close_mean - open_mean)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['oct_open', 'oct_close', 'oct_buy', 'oct_sell']] = bta.open_close_trigger(df['open'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.open_close_trigger(length=10, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.open_close_trigger(df['open'], df['close'])
    feature = result['oct_open']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("open_close_trigger", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(open_close_trigger)


if __name__ == "__main__":
    test()
