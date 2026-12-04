"""Zero Exponential Moving Average indicator (Series-first API)."""
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    calculate_ema,
    get_offset,
    resolve_fillna,
    verify_series,
)


def zero_exponential_moving_average(
    close: pd.Series,
    *,
    period: int = 21,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Zero Exponential Moving Average (ZEMA)."""
    period = max(int(period), 1)

    close = verify_series(close, period)
    if close is None:
        return None

    offset = get_offset(offset)

    ema1 = calculate_ema(close, span=period)
    ema2 = calculate_ema(ema1, span=period)
    zema = 2 * ema1 - ema2

    name = "zema"
    if prefix:
        name = f"{prefix}_{name}"
    zema.name = name

    zema = apply_offset_and_fill(zema, offset=offset, fillna=resolve_fillna(fillna))
    return zema


zero_exponential_moving_average.__doc__ = """
Name:
    Zero Exponential Moving Average (ZEMA)

Description:
    Applies the classic zero-lag EMA formula (2*EMA - EMA of EMA) to reduce lag relative
        to a standard exponential moving average.

Parameters:
    - close (pandas.Series): Closing prices.
    - period (int): Primary lookback period. Default is 21.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``zema``.

Column meaning + practical usage:
    zema:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['zema'] = bta.zero_exponential_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.zero_exponential_moving_average(df['close'])
    df['custom_zero_exponential_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.zero_exponential_moving_average(df['close']).rename('zero_exponential_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.zero_exponential_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'zema']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """
    Test function for the zero_exponential_moving_average indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the zero_exponential_moving_average indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['zero_exponential_moving_average'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
