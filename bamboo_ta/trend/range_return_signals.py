"""Closed-bar Range Return Signals calculation."""

import pandas as pd
from bamboo_ta._pine_series import cross_up, cross_down
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def range_return_signals(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Range Return Signals."""
    positive(length=length)
    if any(
        verify_series(series, 1) is None
        for series in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Use closing extrema. Flag the first bar after a wick ceases touching resistance or
    # support, plus midpoint crossings.
    resistance = close.rolling(length).max()
    support = close.rolling(length).min()
    touched_high = high >= resistance
    touched_low = low <= support
    midpoint = (resistance + support) / 2
    values = (
        resistance,
        support,
        midpoint,
        touched_high.shift() & (high < resistance),
        touched_low.shift() & (low > support),
        cross_up(close - midpoint),
        cross_down(close - midpoint),
    )
    result = pd.DataFrame(
        dict(
            zip(
                [
                    "rrs_high",
                    "rrs_low",
                    "rrs_mid",
                    "rrs_resistance",
                    "rrs_support",
                    "rrs_up",
                    "rrs_down",
                ],
                values,
                strict=True,
            )
        ),
        index=high.index,
    )
    for column in ["rrs_resistance", "rrs_support", "rrs_up", "rrs_down"]:
        result[column] = result[column].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


range_return_signals.__doc__ = """
Name:
    Range Return Signals

Description:
    Use closing extrema. Flag the first bar after a wick ceases touching resistance or
    support, plus midpoint crossings.
    First non-missing values on the default reference path (one-based): rrs_high=20, rrs_low=20, rrs_mid=20, rrs_resistance=1, rrs_support=1, rrs_up=1, rrs_down=1.

Sources:
    Canhoto-Medium, Pine Script v6, archive 133650, revision 234390 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/wAcL92Fw_Support%20%26%20Resistance%20Aries.pine

Formula:
    Use closing extrema. Flag the first bar after a wick ceases touching resistance or support, plus midpoint crossings.

Availability:
    Leading missing rows on the default reference input: 19
    (rrs_high, rrs_low, rrs_mid); 0 (rrs_resistance, rrs_support, rrs_up, rrs_down). A zero
    flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Resistance and support flags mark the first bar after a touch stops. Up and down track
    separate midpoint crossings. The default 20-bar range cannot confirm a return before bar
    21.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rrs_high, rrs_low, rrs_mid, rrs_resistance, rrs_support, rrs_up, rrs_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    rrs_high:
        Calculation in local variables: close.rolling(length).max()
    rrs_low:
        Calculation in local variables: close.rolling(length).min()
    rrs_mid:
        Calculation in local variables: (resistance + support) / 2
    rrs_resistance:
        Calculation in local variables: touched_high.shift() & (high < resistance)
    rrs_support:
        Calculation in local variables: touched_low.shift() & (low > support)
    rrs_up:
        Calculation in local variables: cross_up(close - midpoint)
    rrs_down:
        Calculation in local variables: cross_down(close - midpoint)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rrs_high', 'rrs_low', 'rrs_mid', 'rrs_resistance', 'rrs_support', 'rrs_up', 'rrs_down']] = bta.range_return_signals(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.range_return_signals(length=22, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.range_return_signals(df['high'], df['low'], df['close'])
    feature = result['rrs_high']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("range_return_signals", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Extrema require complete windows. Undefined ratios
    remain missing. Signals are zero during warm-up.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(range_return_signals)


if __name__ == "__main__":
    test()
