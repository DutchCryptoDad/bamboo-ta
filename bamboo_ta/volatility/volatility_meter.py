"""Closed-bar Volatility Meter calculation."""

import pandas as pd
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volatility_meter(
    close: pd.Series,
    length: int = 10,
    smooth: int = 15,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Volatility Meter."""
    positive(length=length, smooth=smooth)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    # Average absolute close differences then apply a second simple average.
    mean_change = mean(close.diff().abs(), length)
    values = (mean_change, mean(mean_change, smooth))
    result = pd.DataFrame(
        dict(zip(["vmet_absolute_mean", "vmet_signal"], values, strict=True)), index=close.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volatility_meter.__doc__ = """
Name:
    Volatility Meter

Description:
    Average absolute close differences then apply a second simple average.
    First non-missing values on the default reference path (one-based): vmet_absolute_mean=11, vmet_signal=25.

Sources:
    racer8, Pine Script v4, archive 109550, revision 204253 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/VtZsKkCX_Volatility%20Meter.pine

Formula:
    Average absolute close differences then apply a second simple average.

Availability:
    Leading missing rows on the default reference input: 10
    (vmet_absolute_mean); 24 (vmet_signal). A zero flag can precede valid inputs. Evaluate
    signals on closed candles.

Interpretation:
    The first line measures typical absolute movement in price units. Above its smoothed
    signal, recent movement exceeds its slower reference. Direction is discarded.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 10.
    - smooth (int): Smooth in bars. Default is 15.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vmet_absolute_mean, vmet_signal.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vmet_absolute_mean:
        Calculation in local variables: mean(close.diff().abs(), length)
    vmet_signal:
        Calculation in local variables: mean(mean_change, smooth)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vmet_absolute_mean', 'vmet_signal']] = bta.volatility_meter(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.volatility_meter(length=12, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.volatility_meter(df['close'])
    feature = result['vmet_absolute_mean']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volatility_meter", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volatility_meter)


if __name__ == "__main__":
    test()
