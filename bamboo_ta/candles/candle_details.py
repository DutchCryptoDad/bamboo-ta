"""Closed-bar Candle Details calculation."""

import pandas as pd
import numpy as np
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def candle_details(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Candle Details."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            high,
            low,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Measure upper shadow, absolute body and lower shadow. Optional trailing smoothing defaults
    # to one bar.
    values = (
        mean(high - np.maximum(close, open_), length),
        mean((close - open_).abs(), length),
        mean(np.minimum(close, open_) - low, length),
    )
    result = pd.DataFrame(
        dict(zip(["cdet_top", "cdet_body", "cdet_bottom"], values, strict=True)), index=open_.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


candle_details.__doc__ = """
Name:
    Candle Details

Description:
    Measure upper shadow, absolute body and lower shadow. Optional trailing smoothing defaults
    to one bar.
    First non-missing values on the default reference path (one-based): cdet_top=1, cdet_body=1, cdet_bottom=1.

Sources:
    i_am_late, Pine Script v6, archive 101134, revision 193918 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/Mwf2xBj5_Candle%20Details.pine

Formula:
    Measure upper shadow, absolute body and lower shadow. Optional trailing smoothing defaults to one bar.

Availability:
    Leading missing rows on the default reference input: 0
    (cdet_top, cdet_body, cdet_bottom). A zero flag can precede valid inputs. Evaluate signals
    on closed candles.

Interpretation:
    Top and bottom measure the shadows above and below the real body. Body is absolute and
    therefore omits direction. At length 1 the three parts sum to high minus low.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 1.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns cdet_top, cdet_body, cdet_bottom.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    cdet_top:
        Calculation in local variables: mean(high - np.maximum(close, open_), length)
    cdet_body:
        Calculation in local variables: mean((close - open_).abs(), length)
    cdet_bottom:
        Calculation in local variables: mean(np.minimum(close, open_) - low, length)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['cdet_top', 'cdet_body', 'cdet_bottom']] = bta.candle_details(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.candle_details(length=3, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.candle_details(df['open'], df['high'], df['low'], df['close'])
    feature = result['cdet_top']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("candle_details", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(candle_details)


if __name__ == "__main__":
    test()
