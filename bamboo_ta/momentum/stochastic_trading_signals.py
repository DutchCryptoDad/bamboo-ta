"""Closed-bar Stochastic Trading Signals calculation for Expansion 004."""

import pandas as pd

from bamboo_ta._pine_series import mean, location, cross_up, cross_down
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def stochastic_trading_signals(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    period_k: int = 14,
    smooth_k: int = 3,
    smooth_d: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Stochastic Trading Signals."""
    positive(period_k=period_k, smooth_k=smooth_k, smooth_d=smooth_d)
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

    # Cross smoothed stochastic K and D with both strictly below 20 or above 80.
    sts_k = mean(100 * location(close, high, low, period_k), smooth_k)
    sts_d = mean(sts_k, smooth_d)
    sts_buy = (cross_up(sts_k - sts_d) & (sts_k < 20) & (sts_d < 20)).astype(int)
    sts_short = (cross_down(sts_k - sts_d) & (sts_k > 80) & (sts_d > 80)).astype(int)
    result = pd.DataFrame(
        {
            "sts_k": sts_k,
            "sts_d": sts_d,
            "sts_buy": sts_buy,
            "sts_short": sts_short,
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


stochastic_trading_signals.__doc__ = """
Name:
    Stochastic Trading Signals

Description:
    Cross smoothed stochastic K and D with both strictly below 20 or above 80.
    First non-missing values on the default reference path (one-based): sts_k=3, sts_d=5, sts_buy=1, sts_short=1.

Sources:
    Dynamictradingstrategies, Pine Script v5, archive 31958, revision 59162 (MPL-2.0).
    https://github.com/anilkagita-code/fin_aiml/blob/c3fc34f4955875e55fa942aac8389cd3cf47af54/301_backtesting_strategies/pinescripts/02_Ex_I_STOCHASTIC%2BTRADING%2BSIGNALS%2BWITH%2BALERTS.pine

Formula:
    Cross smoothed stochastic K and D with both strictly below 20 or above 80.

Availability:
    Leading missing rows on the default reference input: 2
    (sts_k); 4 (sts_d); 0 (sts_buy, sts_short). A zero flag can precede valid inputs. Evaluate
    signals on closed candles.

Interpretation:
    Read sts_buy, sts_short as directional conditions. Check the preceding candle to
    distinguish a new activation from a continuing condition.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - period_k (int): Period k in bars. Default is 14.
    - smooth_k (int): Smooth k in bars. Default is 3.
    - smooth_d (int): Smooth d in bars. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns sts_k, sts_d, sts_buy, sts_short.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    sts_k:
        Calculation in local variables: mean(100 * location(close, high, low, period_k), smooth_k)
    sts_d:
        Calculation in local variables: mean(sts_k, smooth_d)
    sts_buy:
        Calculation in local variables: (cross_up(sts_k - sts_d) & (sts_k < 20) & (sts_d <
        20)).astype(int)
    sts_short:
        Calculation in local variables: (cross_down(sts_k - sts_d) & (sts_k > 80) & (sts_d >
        80)).astype(int)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['sts_k', 'sts_d', 'sts_buy', 'sts_short']] = bta.stochastic_trading_signals(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.stochastic_trading_signals(period_k=17, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.stochastic_trading_signals(df['high'], df['low'], df['close'])
    feature = result['sts_k']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("stochastic_trading_signals", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(stochastic_trading_signals)


if __name__ == "__main__":
    test()
