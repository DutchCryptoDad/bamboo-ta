"""Closed-bar Range Reentry Signals calculation."""

import pandas as pd
from bamboo_ta._pine_series import mean, cross_up, cross_down
from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_windows import positive, bounded
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def range_reentry_signals(
    close: pd.Series,
    length: int = 20,
    multiplier: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Range Reentry Signals."""
    positive(length=length)
    bounded(multiplier, 0)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    # Detect a return through the lower band from below or through the upper band from above.
    # Ignore decorative target levels.
    basis = mean(close, length)
    width = deviation(close, length) * multiplier
    values = (
        basis,
        basis + width,
        basis - width,
        cross_up(close - (basis - width)),
        cross_down(close - (basis + width)),
    )
    result = pd.DataFrame(
        dict(
            zip(
                ["rrsband_basis", "rrsband_upper", "rrsband_lower", "rrsband_buy", "rrsband_sell"],
                values,
                strict=True,
            )
        ),
        index=close.index,
    )
    for column in ["rrsband_buy", "rrsband_sell"]:
        result[column] = result[column].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


range_reentry_signals.__doc__ = """
Name:
    Range Reentry Signals

Description:
    Detect a return through the lower band from below or through the upper band from above.
    Ignore decorative target levels.
    First non-missing values on the default reference path (one-based): rrsband_basis=20, rrsband_upper=20, rrsband_lower=20, rrsband_buy=1, rrsband_sell=1.

Sources:
    KetBotAI, Pine Script v5, archive 129443, revision 229091 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/rVEaQmv2_Adaptive%20Range%20Scalper%20-%20KetBotAI.pine

Formula:
    Detect a return through the lower band from below or through the upper band from above. Ignore decorative target levels.

Availability:
    Leading missing rows on the default reference input: 19
    (rrsband_basis, rrsband_upper, rrsband_lower); 0 (rrsband_buy, rrsband_sell). A zero flag
    can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Buy crosses back above the lower band and sell crosses back below the upper band. A price
    remaining outside the band produces no fresh re-entry.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - multiplier (float): Multiplier. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rrsband_basis, rrsband_upper, rrsband_lower, rrsband_buy, rrsband_sell.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    rrsband_basis:
        Calculation in local variables: mean(close, length)
    rrsband_upper:
        Calculation in local variables: basis + width
    rrsband_lower:
        Calculation in local variables: basis - width
    rrsband_buy:
        Calculation in local variables: cross_up(close - (basis - width))
    rrsband_sell:
        Calculation in local variables: cross_down(close - (basis + width))

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rrsband_basis', 'rrsband_upper', 'rrsband_lower', 'rrsband_buy', 'rrsband_sell']] = bta.range_reentry_signals(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.range_reentry_signals(length=22, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.range_reentry_signals(df['close'])
    feature = result['rrsband_basis']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("range_reentry_signals", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(range_reentry_signals)


if __name__ == "__main__":
    test()
