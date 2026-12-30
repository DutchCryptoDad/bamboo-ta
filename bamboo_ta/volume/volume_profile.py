"""Bamboo TA calculations for volume profile."""

# -*- coding: utf-8 -*-
# volume_profile.py (refactored)

import pandas as pd
import numpy as np
from bamboo_ta.utils import (
    verify_series,
)


def volume_profile(
    close: pd.Series,
    volume: pd.Series,
    width: int = 10,
    sort_close: bool = False,
) -> pd.DataFrame:
    """Volume Profile."""
    close = verify_series(close, 2)
    volume = verify_series(volume, 2)

    if close is None or volume is None:
        return None

    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)

    width = int(width) if width > 0 else 10

    df_copy = pd.DataFrame(
        {
            "close": close,
            "volume": volume,
        }
    )
    df_copy.loc[:, "price_change"] = df_copy["close"].diff().fillna(0)
    df_copy.loc[:, "signed_price"] = np.where(df_copy["price_change"] >= 0, 1, -1)
    df_copy.loc[:, "pos_volume"] = np.where(df_copy["signed_price"] > 0, df_copy["volume"], 0)
    df_copy.loc[:, "neg_volume"] = np.where(df_copy["signed_price"] < 0, -df_copy["volume"], 0)

    if sort_close:
        df_copy.loc[:, "mean_price"] = df_copy["close"]
        bins = pd.cut(df_copy["close"], width, include_lowest=True, precision=2)
        vpdf = df_copy.groupby(bins).agg(
            mean_price=("mean_price", "mean"),
            pos_volume=("pos_volume", "sum"),
            neg_volume=("neg_volume", "sum"),
        )
        vpdf.loc[:, "low_price"] = [interval.left for interval in vpdf.index]
        vpdf.loc[:, "high_price"] = [interval.right for interval in vpdf.index]
        vpdf = vpdf.reset_index(drop=True)
        vpdf = vpdf[["low_price", "mean_price", "high_price", "pos_volume", "neg_volume"]]
    else:
        split_indices = np.array_split(np.arange(len(df_copy)), width)
        result = []
        for idx in split_indices:
            if len(idx) == 0:
                continue
            r = df_copy.iloc[idx]
            section = {
                "low_price": r["close"].min(),
                "mean_price": r["close"].mean(),
                "high_price": r["close"].max(),
                "pos_volume": r["pos_volume"].sum(),
                "neg_volume": r["neg_volume"].sum(),
            }
            result.append(section)
        vpdf = pd.DataFrame(result)

    vpdf.loc[:, "total_volume"] = vpdf["pos_volume"] + vpdf["neg_volume"]
    return vpdf


volume_profile.__doc__ = """
Name:
    Volume Profile

Description:
    Volume Profile (VP)

Sources:
    Bamboo TA implementation in bamboo_ta.volume.volume_profile. See Description and More info
    for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)
    width = int(width) if width > 0 else 10
    df_copy.loc[:, 'price_change'] = df_copy['close'].diff().fillna(0)
    df_copy.loc[:, 'signed_price'] = np.where(df_copy['price_change'] >= 0, 1, -1)
    df_copy.loc[:, 'pos_volume'] = np.where(df_copy['signed_price'] > 0, df_copy['volume'], 0)
    df_copy.loc[:, 'neg_volume'] = np.where(df_copy['signed_price'] < 0, -df_copy['volume'], 0)
    bins = pd.cut(df_copy['close'], width, include_lowest=True, precision=2)

Availability:
    Leading missing rows on the default reference input: 0
    (low_price, mean_price, high_price, pos_volume, neg_volume, total_volume).

Interpretation:
    Read low_price alongside mean_price on the same row. The individual fields are described
    below.

Parameters:
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - width (int): Used in width > 0. Default is 10.
    - sort_close (bool): Enable the sort close option when true. Default is False.

Returns:
    pd.DataFrame: Columns ``low_price``, ``mean_price``, ``high_price``, ``pos_volume``, ``neg_volume``, ``total_volume``.

Column meaning + practical usage:
    low_price:
        Calculation in local variables: r['close'].min()
    mean_price:
        Calculation in local variables: r['close'].mean()
    high_price:
        Calculation in local variables: r['close'].max()
    pos_volume:
        Calculation in local variables: r['pos_volume'].sum()
    neg_volume:
        Calculation in local variables: r['neg_volume'].sum()
    total_volume:
        total volume (Volume Profile). Access this field with result['total_volume'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return the standalone analysis table
    result = bta.volume_profile(df['close'], df['volume'])

    # Method 2: Access an individual output
    result = bta.volume_profile(df['close'], df['volume'])
    primary = result['low_price']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

    # Method 3: Call through the pandas accessor
    result = df.bta.volume_profile()

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_profile", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for volume_profile."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["volume_profile"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as err:
        print(f"Error during testing: {err}")


if __name__ == "__main__":
    test()
