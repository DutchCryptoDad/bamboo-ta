"""Closed-bar calculation for archive study 125902."""

import pandas as pd

from bamboo_ta._pine_stats import ema, ratio
from bamboo_ta._pine_series import highest
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def short_long_volatility(
    close: pd.Series,
    smoothing: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate short long volatility."""
    positive(smoothing=smoothing)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # EMA of absolute changes normalized by running and 100-bar peaks with inverted short plot
    # and reciprocal spread.
    change = close.diff().abs()
    slv_long = ema(ratio(change, change.cummax()), smoothing)
    recent = ema(ratio(change, highest(change, 100)), smoothing)
    slv_short = 1 - recent
    slv_derivative = 1 + ratio(slv_long, recent).where(slv_long != 0)
    result = pd.DataFrame(
        {
            "slv_long": slv_long,
            "slv_short": slv_short,
            "slv_derivative": slv_derivative,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


short_long_volatility.__doc__ = """
Name:
    Short Long Volatility

Description:
    Closed-bar outputs for [RS]Short vs. Long Volatility.
    First finite candle on the reference path (one-based):
    slv_long=2, slv_short=2, slv_derivative=2.

Sources:
    RicardoSantos, Pine Script v4, archive 125902, revision 224686.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/nehXKkca_%5BRS%5DShort%20vs.%20Long%20Volatility.pine

Formula:
    EMA of absolute changes normalized by running and 100-bar peaks with inverted short plot and reciprocal spread.

Availability:
    Leading missing rows on the default reference input: 1
    (slv_long, slv_short, slv_derivative). A zero flag can precede valid inputs. Evaluate
    signals on closed candles.

Interpretation:
    Read slv_long, slv_short as directional conditions. Check the preceding candle to
    distinguish a new activation from a continuing condition.

Parameters:
    - close (pd.Series): Candle close values.
    - smoothing (int): Smoothing in bars. Default is 1.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns slv_long, slv_short, slv_derivative.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    slv_long:
        Calculation in local variables: ema(ratio(change, change.cummax()), smoothing)
    slv_short:
        Calculation in local variables: 1 - recent
    slv_derivative:
        Calculation in local variables: 1 + ratio(slv_long, recent).where(slv_long != 0)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['slv_long', 'slv_short', 'slv_derivative']
    df[columns] = bta.short_long_volatility(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.short_long_volatility(smoothing=3, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.short_long_volatility(df['close'])
    feature = result['slv_long']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("short_long_volatility", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(short_long_volatility)


if __name__ == "__main__":
    test()
