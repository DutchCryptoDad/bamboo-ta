"""Independent calculation for archive study 4045."""

import pandas as pd

from bamboo_ta._pine_stats import deviation, ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volatility_trigger_index(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate volatility trigger index at candle close."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # Take the population deviation of percentage price changes measured over the same window.
    prior = close.shift(length)
    volatility_trigger = deviation(100 * ratio(close - prior, prior), length)
    result = pd.DataFrame(
        {
            "volatility_trigger": volatility_trigger,
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volatility_trigger_index.__doc__ = """
Name:
    Volatility Trigger Index

Description:
    The original threshold colors are presentation settings. The output is in
    percentage points.
    Earliest meaningful default value or event on a dense series: candle 40.

Sources:
    ExpensiveJok, Pine Script v5, archive 4045, revision 4059.
    https://www.tradingview.com/script/YLeS9WVf/

Formula:
    Take the population deviation of percentage price changes measured over the same
    window.

Availability:
    Leading missing rows on the default reference input: 39
    (volatility_trigger). A zero flag can precede valid inputs. Evaluate signals on closed
    candles.

Interpretation:
    Use volatility_trigger as the Volatility Trigger Index output. Compare consecutive valid
    observations on the original candle index.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Calculation window. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns volatility_trigger.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    volatility_trigger:
        Calculation in local variables: deviation(100 * ratio(close - prior, prior), length)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['volatility_trigger']
    df[columns] = bta.volatility_trigger_index(df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.volatility_trigger_index(length=10, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.volatility_trigger_index(df['close'])
    feature = result['volatility_trigger']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volatility_trigger_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volatility_trigger_index)


if __name__ == "__main__":
    test()
