"""Closed-bar Harmonic System calculation."""

import pandas as pd
import numpy as np
from bamboo_ta._pine_series import mean, cross_up, cross_down
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def harmonic_system(
    close: pd.Series,
    length: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Harmonic System."""
    positive(length=length)
    if any(verify_series(series, 1) is None for series in (close,)):
        return None
    close = close.astype(float)
    # Cascade six harmonic averages starting at the previous close. Cross the minimum of stages
    # one through three above the maximum of four through six. For sells compare stages one and
    # two against three and four.
    stage = close.shift()
    stages = []
    for _ in range(6):
        inverse = mean(1 / stage.where(stage != 0), length)
        stage = 1 / inverse.where(inverse != 0)
        stages.append(stage)
    stage_one, stage_two, stage_three, stage_four, stage_five, stage_six = stages
    total = sum((1 / stage for stage in stages))
    balance = 6 / total.where(total != 0)
    values = (
        stage_one,
        stage_two,
        stage_three,
        stage_four,
        stage_five,
        stage_six,
        balance,
        cross_up(
            np.minimum(np.minimum(stage_one, stage_two), stage_three)
            - np.maximum(np.maximum(stage_four, stage_five), stage_six)
        ),
        cross_down(np.minimum(stage_one, stage_two) - np.maximum(stage_three, stage_four)),
    )
    result = pd.DataFrame(
        dict(
            zip(
                [
                    "hs_t1",
                    "hs_t2",
                    "hs_t3",
                    "hs_t4",
                    "hs_t5",
                    "hs_t6",
                    "hs_balance",
                    "hs_buy",
                    "hs_sell",
                ],
                values,
                strict=True,
            )
        ),
        index=close.index,
    )
    for column in ["hs_buy", "hs_sell"]:
        result[column] = result[column].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


harmonic_system.__doc__ = """
Name:
    Harmonic System

Description:
    Cascade six harmonic averages starting at the previous close. Cross the minimum of stages
    one through three above the maximum of four through six. For sells compare stages one and
    two against three and four.
    First non-missing values on the default reference path (one-based): hs_t1=4, hs_t2=6, hs_t3=8, hs_t4=10, hs_t5=12, hs_t6=14, hs_balance=14, hs_buy=1, hs_sell=1.

Sources:
    ceyhun, Pine Script v4, archive 91278, revision 181724 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/CRg2HrGP_Harmonic%20System.pine

Formula:
    Cascade six harmonic averages starting at the previous close. Cross the minimum of stages one through three above the maximum of four through six. For sells compare stages one and two against three and four.

Availability:
    Leading missing rows on the default reference input: 3
    (hs_t1); 5 (hs_t2); 7 (hs_t3); 9 (hs_t4); 11 (hs_t5); 13 (hs_t6, hs_balance); 0 (hs_buy,
    hs_sell). A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    T1 through T6 are successive smoothing stages and balance is their harmonic mean. Buy and
    sell use different stage groups. A rise through balance alone triggers neither condition.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hs_t1, hs_t2, hs_t3, hs_t4, hs_t5, hs_t6, hs_balance, hs_buy, hs_sell.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    hs_t1:
        hs t1 (Harmonic System). Access this field with result['hs_t1'].
    hs_t2:
        hs t2 (Harmonic System). Access this field with result['hs_t2'].
    hs_t3:
        hs t3 (Harmonic System). Access this field with result['hs_t3'].
    hs_t4:
        hs t4 (Harmonic System). Access this field with result['hs_t4'].
    hs_t5:
        hs t5 (Harmonic System). Access this field with result['hs_t5'].
    hs_t6:
        hs t6 (Harmonic System). Access this field with result['hs_t6'].
    hs_balance:
        Calculation in local variables: 6 / total.where(total != 0)
    hs_buy:
        Calculation in local variables: cross_up(np.minimum(np.minimum(stage_one, stage_two),
        stage_three) - np.maximum(np.maximum(stage_four, stage_five), stage_six))
    hs_sell:
        Calculation in local variables: cross_down(np.minimum(stage_one, stage_two) -
        np.maximum(stage_three, stage_four))

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['hs_t1', 'hs_t2', 'hs_t3', 'hs_t4', 'hs_t5', 'hs_t6', 'hs_balance', 'hs_buy', 'hs_sell']] = bta.harmonic_system(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.harmonic_system(length=5, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.harmonic_system(df['close'])
    feature = result['hs_t1']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("harmonic_system", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(harmonic_system)


if __name__ == "__main__":
    test()
