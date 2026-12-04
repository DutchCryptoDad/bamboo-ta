# -*- coding: utf-8 -*-
# momentum_divergence.py
import pandas as pd

from bamboo_ta.utils import verify_series, get_offset, finalize_dataframe


def momentum_divergence(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    mom_length: int = 10,
    bb_length: int = 20,
    bb_dev: float = 2.0,
    lookback: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Momentum Divergence."""
    min_length = max(mom_length, bb_length, lookback)
    high = verify_series(high, min_length)
    low = verify_series(low, min_length)
    close = verify_series(close, min_length)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None

    mom = close.diff(mom_length)
    mom_mean = mom.rolling(window=bb_length).mean()
    mom_std = mom.rolling(window=bb_length).std()
    upper_band = mom_mean + bb_dev * mom_std
    lower_band = mom_mean - bb_dev * mom_std

    buy = (mom < lower_band).astype(int)
    sell = (mom > upper_band).astype(int)

    highest_high = high.rolling(window=lookback).max()
    lowest_low = low.rolling(window=lookback).min()
    coh = (high >= highest_high).astype(int)
    col = (low <= lowest_low).astype(int)

    result = pd.DataFrame(
        {
            "momentum_divergence_mom": mom,
            "momentum_divergence_upperb": upper_band,
            "momentum_divergence_lowerb": lower_band,
            "momentum_divergence_buy": buy,
            "momentum_divergence_sell": sell,
            "momentum_divergence_coh": coh,
            "momentum_divergence_col": col,
        }
    )

    if prefix:
        result = result.rename(columns={col: f"{prefix}_{col}" for col in result.columns})

    return finalize_dataframe(result, offset=offset, fillna=fillna)


momentum_divergence.__doc__ = """
Name:
    Momentum Divergence

Description:
    Calculates close-based momentum, overlays Bollinger Bands to highlight
        overbought/oversold momentum extremes, and flags potential divergence
        signals when price makes new highs/lows.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - mom_length (int): Controls the mom length calculation. Default is 10.
    - bb_length (int): Controls the bb length calculation. Default is 20.
    - bb_dev (float): Controls the bb dev calculation. Default is 2.0.
    - lookback (int): Controls the lookback calculation. Default is 30.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``momentum_divergence_mom``, ``momentum_divergence_upperb``, ``momentum_divergence_lowerb``, ``momentum_divergence_buy``, ``momentum_divergence_sell``, ``momentum_divergence_coh``, ``momentum_divergence_col``.

Column meaning + practical usage:
    momentum_divergence_mom:
        Output component; interpret its level or state using the Description and Formula above.
    momentum_divergence_upperb:
        Output component; interpret its level or state using the Description and Formula above.
    momentum_divergence_lowerb:
        Output component; interpret its level or state using the Description and Formula above.
    momentum_divergence_buy:
        Output component; interpret its level or state using the Description and Formula above.
    momentum_divergence_sell:
        Output component; interpret its level or state using the Description and Formula above.
    momentum_divergence_coh:
        Output component; interpret its level or state using the Description and Formula above.
    momentum_divergence_col:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['momentum_divergence_mom', 'momentum_divergence_upperb', 'momentum_divergence_lowerb', 'momentum_divergence_buy', 'momentum_divergence_sell', 'momentum_divergence_coh', 'momentum_divergence_col']
    df[columns] = bta.momentum_divergence(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.momentum_divergence(df['high'], df['low'], df['close'])
    df['custom_momentum_divergence_mom'] = result['momentum_divergence_mom']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.momentum_divergence(df['high'], df['low'], df['close']).add_prefix('momentum_divergence_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'momentum_divergence_upperb', 'momentum_divergence_lowerb']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """Run the generic indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['momentum_divergence'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
