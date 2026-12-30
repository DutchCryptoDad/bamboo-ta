"""Pi Cycle Top for closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_up, mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def pi_cycle_top(
    close: pd.Series,
    slow: int = 350,
    fast: int = 111,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare two long-term averages on completed daily Bitcoin data."""
    positive(slow=slow, fast=fast)
    if any(verify_series(series, 1) is None for series in (close,)):
        return None
    close = close.astype(float)
    # Compare twice the long SMA with the short SMA.
    upper = 2 * mean(close, slow)
    lower = mean(close, fast)
    values = upper, lower, cross_up(lower - upper)
    result = pd.DataFrame(
        dict(zip(["pi_long", "pi_short", "pi_top"], values, strict=True)), index=close.index
    )
    for label in ["pi_top"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


pi_cycle_top.__doc__ = """
Name:
    Pi Cycle Top

Description:
    Compare two long-term averages on completed daily Bitcoin data.

Sources:
    Pi Cycle Bitcoin top indicator by BilzerianCandle, Pine v4, revision 210905 (MPL-2.0).
    https://www.tradingview.com/script/bdq8ms4m-Pi-Cycle-Bitcoin-top-indicator/

Formula:
    Compare twice the long SMA with the short SMA. Supply already aggregated closes. The first
    crossover requires both windows and one more bar.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    Read warm-up behavior in Formula.
    An initial zero flag does not imply readiness.

Interpretation:
    Doubled long average. Read flags on the bar that confirms the condition.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - slow (int): Slow lookback. Default is 350.
    - fast (int): Fast lookback. Default is 111.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pi_long, pi_short, pi_top. Empty input returns None. A prefix adds
    prefix_ before each column.

Column meaning + practical usage:
    pi_long:
        Doubled long average.
    pi_short:
        Short average.
    pi_top:
        Short average crosses above doubled long.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['pi_long', 'pi_short', 'pi_top']] = bta.pi_cycle_top(df['close'])

    # Method 2: Inspect one output
    result = bta.pi_cycle_top(df['close'])
    feature = result['pi_long']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.pi_cycle_top(slow=352, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("pi_cycle_top", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Inspect event rows with result.loc[result['pi_top'] != 0].
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(pi_cycle_top)


if __name__ == "__main__":
    test()
