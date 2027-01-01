"""Independent calculation for archive study 15440."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def alpha_sutte(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate alpha sutte at candle close."""
    positive(length=length)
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

    # Weight three consecutive price changes by half the more recent close divided by the sum of
    # each pair. Add their mean to the previous close.
    weights = ratio(close.diff() * close, 2 * (close + close.shift()))
    sutte_estimate = close.shift() + weights.shift().rolling(3).mean()
    middle = (close + close.shift()) / 2
    lower = middle + close - low
    upper = middle + high - close
    sutte_low = lower.rolling(length).mean()
    sutte_high = upper.rolling(length).mean()
    sutte_combo = (sutte_estimate + (lower + upper) / 2) / 2
    result = pd.DataFrame(
        {
            "sutte_estimate": sutte_estimate,
            "sutte_low": sutte_low,
            "sutte_high": sutte_high,
            "sutte_combo": sutte_combo,
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


alpha_sutte.__doc__ = """
Name:
    Alpha-Sutte Model

Description:
    The estimate starts on candle five using only earlier closes. The bands and
    combination use current data.
    Earliest meaningful default value or event on a dense series: candle 2.

Sources:
    SegaRKO, Pine Script v4, archive 15440, revision 22650.
    https://github.com/webclinic017/Financial-Models-PineScript-/blob/34d7182795819c1efc7b034af4c3af9ab19b1376/%CE%B1-Sutte%20Model

Formula:
    Weight three consecutive price changes by half the more recent close divided by
    the sum of each pair. Add their mean to the previous close.

Availability:
    Leading missing rows on the default reference input: 4
    (sutte_estimate, sutte_combo); 1 (sutte_low, sutte_high). A zero flag can precede valid
    inputs. Evaluate signals on closed candles.

Interpretation:
    Read sutte_estimate alongside sutte_low on the same row. The individual fields are
    described below.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Calculation window. Default is 1.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns sutte_estimate, sutte_low, sutte_high, sutte_combo.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    sutte_estimate:
        Calculation in local variables: close.shift() + weights.shift().rolling(3).mean()
    sutte_low:
        Calculation in local variables: lower.rolling(length).mean()
    sutte_high:
        Calculation in local variables: upper.rolling(length).mean()
    sutte_combo:
        Calculation in local variables: (sutte_estimate + (lower + upper) / 2) / 2

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['sutte_estimate', 'sutte_low', 'sutte_high', 'sutte_combo']
    df[columns] = bta.alpha_sutte(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.alpha_sutte(length=5, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.alpha_sutte(df['high'], df['low'], df['close'])
    feature = result['sutte_estimate']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("alpha_sutte", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(alpha_sutte)


if __name__ == "__main__":
    test()
