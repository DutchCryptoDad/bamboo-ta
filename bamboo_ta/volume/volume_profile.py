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
    df_copy.loc[:, "pos_volume"] = np.where(
        df_copy["signed_price"] > 0, df_copy["volume"], 0
    )
    df_copy.loc[:, "neg_volume"] = np.where(
        df_copy["signed_price"] < 0, -df_copy["volume"], 0
    )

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
        vpdf = vpdf[
            ["low_price", "mean_price", "high_price", "pos_volume", "neg_volume"]
        ]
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

Parameters:
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - width (int): Controls the width calculation. Default is 10.
    - sort_close (bool): Controls the sort close calculation. Default is False.

Returns:
    pd.DataFrame: Columns ``low_price``, ``mean_price``, ``high_price``, ``pos_volume``, ``neg_volume``, ``total_volume``.

Column meaning + practical usage:
    low_price:
        Output component; interpret its level or state using the Description and Formula above.
    mean_price:
        Output component; interpret its level or state using the Description and Formula above.
    high_price:
        Output component; interpret its level or state using the Description and Formula above.
    pos_volume:
        Output component; interpret its level or state using the Description and Formula above.
    neg_volume:
        Output component; interpret its level or state using the Description and Formula above.
    total_volume:
        Output component; interpret its level or state using the Description and Formula above.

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

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """Test function for volume_profile."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['volume_profile'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as err:
        print(f"Error during testing: {err}")


if __name__ == "__main__":
    test()
