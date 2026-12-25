# -*- coding: utf-8 -*-
# populate_leledc_major_minor.py
import numpy as np
import pandas as pd


def populate_leledc_major_minor(
    df: pd.DataFrame,
    maj_qual: np.ndarray,
    min_qual: np.ndarray,
    maj_len: int,
    min_len: int,
) -> pd.DataFrame:
    """Populate LELEDC Major and Minor."""
    bindex_maj, sindex_maj, trend_maj = 0, 0, 0
    bindex_min, sindex_min = 0, 0

    # Candle positions, including repeated labels, follow the input order.
    opens = df["open"].to_numpy()
    closes = df["close"].to_numpy()
    highs = df["high"].to_numpy(dtype=float, na_value=np.nan)
    lows = df["low"].to_numpy(dtype=float, na_value=np.nan)
    maj_qual = np.asarray(maj_qual)
    min_qual = np.asarray(min_qual)
    major = np.full(len(df), np.nan)
    minor = np.zeros(len(df), dtype=int)

    for i in range(1, len(df)):
        close = closes[i]
        short_length = i if i < 4 else 4

        if close > closes[i - short_length]:
            bindex_maj += 1
            bindex_min += 1
        elif close < closes[i - short_length]:
            sindex_maj += 1
            sindex_min += 1

        # Count from the start, but require a complete prior window for extrema.
        if (
            i >= maj_len
            and bindex_maj > maj_qual[i]
            and close < opens[i]
            and highs[i] >= np.fmax.reduce(highs[i - maj_len : i], initial=np.nan)
        ):
            bindex_maj, trend_maj = 0, 1
        elif (
            i >= maj_len
            and sindex_maj > maj_qual[i]
            and close > opens[i]
            and lows[i] <= np.fmin.reduce(lows[i - maj_len : i], initial=np.nan)
        ):
            sindex_maj, trend_maj = 0, -1

        major[i] = trend_maj if trend_maj else np.nan

        if (
            i >= min_len
            and bindex_min > min_qual[i]
            and close < opens[i]
            and highs[i] >= np.fmax.reduce(highs[i - min_len : i], initial=np.nan)
        ):
            bindex_min = 0
            minor[i] = -1
        elif (
            i >= min_len
            and sindex_min > min_qual[i]
            and close > opens[i]
            and lows[i] <= np.fmin.reduce(lows[i - min_len : i], initial=np.nan)
        ):
            sindex_min = 0
            minor[i] = 1

    return pd.DataFrame({"leledc_major": major, "leledc_minor": minor}, index=df.index)


populate_leledc_major_minor.__doc__ = """
Name:
    Populate LELEDC Major and Minor

Description:
    LELEDC (Length and Extreme for Low Exhaustion and Determining Cycle) is an
        indicator system that identifies potential exhaustion points in price action.
        This function calculates both major and minor cycle signals based on quality
        parameters and specific price patterns.
        The major cycle identifies significant trend changes while the minor cycle
        identifies smaller retracements and continuations within the larger trend.
        LELEDC is particularly useful for identifying potential reversal points and
        for determining market cycles.

        The algorithm tracks consecutive movements in a specific direction and generates
        signals when price makes an extreme move (new high/low) after a sufficient number
        of consecutive moves in one direction, combined with a reversal candle pattern.
        Major signals (1/-1) indicate potential significant trend changes.
        Minor signals (1/-1) indicate smaller retracements or continuation patterns.
        Rows and quality arrays are read in positional order. Each extreme requires
        a full window of prior bars, excluding the current bar. The result preserves
        the original index, including repeated labels.

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - maj_qual (numpy.ndarray): Controls the maj qual calculation.
    - min_qual (numpy.ndarray): Controls the min qual calculation.
    - maj_len (int): Controls the maj len calculation.
    - min_len (int): Controls the min len calculation.

Returns:
    pandas.DataFrame: Columns ``leledc_major`` and ``leledc_minor``.

Column meaning + practical usage:
    leledc_major:
        Persistent major-cycle direction, where 1 is bullish and -1 is bearish.
    leledc_minor:
        One-bar minor exhaustion signal, where 1 is bullish and -1 is bearish.

Examples:
    import bamboo_ta as bta
    import numpy as np
    import pandas as pd
    major_quality = np.full(len(df), 6, dtype=int)
    minor_quality = np.full(len(df), 5, dtype=int)

    # Method 1: Return the standalone analysis table
    result = bta.populate_leledc_major_minor(
        df, major_quality, minor_quality, maj_len=20, min_len=10
    )

    # Method 2: Access an individual output
    result = bta.populate_leledc_major_minor(
        df, major_quality, minor_quality, maj_len=20, min_len=10
    )
    primary = result['leledc_major']
    print(primary.tail())

    # Practical usage: keep the indexed signals separate from the input candles
    analysis_table = result.copy()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """
    Test function for the populate_leledc_major_minor indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the populate_leledc_major_minor indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['populate_leledc_major_minor'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
