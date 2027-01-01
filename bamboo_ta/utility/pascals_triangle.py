"""Bamboo TA calculations for pascals triangle."""

# -*- coding: utf-8 -*-
# pascals_triangle.py

import pandas as pd
import numpy as np
from functools import reduce
from operator import mul


def pascals_triangle(n: int = 4, weighted: bool = False, inverse: bool = False) -> pd.DataFrame:
    """Pascal's Triangle."""
    # Input validation
    if not isinstance(n, int) or n < 0:
        raise ValueError("n must be a non-negative integer")

    # Function to calculate combinations (n choose r)
    def combination(n, r):
        # Ensure n and r are non-negative
        n = int(abs(n))
        r = int(abs(r))

        # Special case
        if r > n:
            return 0

        # Optimization: compute nCr = nC(n-r) if r > n/2
        r = min(r, n - r)

        if r == 0:
            return 1

        # Calculate nCr using multiplicative formula
        numerator = reduce(mul, range(n, n - r, -1), 1)
        denominator = reduce(mul, range(1, r + 1), 1)
        return numerator // denominator

    # Calculate Pascal's Triangle values for row n
    triangle = np.array([combination(n=n, r=i) for i in range(0, n + 1)])

    # Calculate sum for weighted version
    triangle_sum = np.sum(triangle)

    # Calculate weights
    triangle_weights = triangle / triangle_sum

    # Calculate inverse weights
    inverse_weights = 1 - triangle_weights

    # Prepare result
    result = pd.DataFrame()

    # Return appropriate array based on parameters
    if weighted and inverse:
        result.loc[:, "pascal_inverse_weights"] = inverse_weights
    elif weighted:
        result.loc[:, "pascal_weights"] = triangle_weights
    else:
        result.loc[:, "pascal"] = triangle

    return result


pascals_triangle.__doc__ = """
Name:
    Pascal's Triangle

Description:
    Generates a row of Pascal's Triangle, optionally weighted or inverse weighted.
        Pascal's Triangle is a triangular array of binomial coefficients, where each number
        is the sum of the two numbers directly above it. It has numerous applications in
        mathematics, particularly in combinatorics, probability, and algebra.
        This implementation can generate:
        1. The raw values of a specific row of Pascal's Triangle
        2. A weighted version where each value is divided by the sum of all values in the row
        3. An inverse weighted version (1 - weighted value)

        https://en.wikipedia.org/wiki/Pascal%27s_triangle

Sources:
    Bamboo TA implementation in bamboo_ta.utility.pascals_triangle. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    n = int(abs(n))
    r = int(abs(r))
    r = min(r, n - r)
    numerator = reduce(mul, range(n, n - r, -1), 1)
    denominator = reduce(mul, range(1, r + 1), 1)
    triangle = np.array([combination(n=n, r=i) for i in range(0, n + 1)])
    triangle_sum = np.sum(triangle)
    triangle_weights = triangle / triangle_sum

Availability:
    Leading missing rows on the default reference input: 0
    (pascal).

Interpretation:
    Use pascal as the Pascal's Triangle output. Compare consecutive valid observations on the
    original candle index.

Parameters:
    - n (int): Used in n < 0. Default is 4.
    - weighted (bool): Enable the weighted option when true. Default is False.
    - inverse (bool): Enable the inverse option when true. Default is False.

Returns:
    pd.DataFrame: Columns ``pascal``.

Column meaning + practical usage:
    pascal:
        Use pascal as the Pascal's Triangle output. Compare consecutive valid observations on
        the original candle index.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return the standalone analysis table
    result = bta.pascals_triangle()

    # Method 2: Access an individual output
    result = bta.pascals_triangle()
    primary = result['pascal']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

    # Method 3: Call through the pandas accessor
    result = df.bta.pascals_triangle()

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("pascals_triangle", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://en.wikipedia.org/wiki/Pascal%27s_triangle
"""


def test():
    """
    Test function for the pascals_triangle indicator.

    This function tests the pascals_triangle function with various parameters
    and displays the results to the console.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Create test cases
        print("Pascal's Triangle Row 4:")
        print(pascals_triangle(n=4))

        print("\nPascal's Triangle Row 4 (weighted):")
        print(pascals_triangle(n=4, weighted=True))

        print("\nPascal's Triangle Row 4 (inverse weighted):")
        print(pascals_triangle(n=4, weighted=True, inverse=True))

        print("\nPascal's Triangle Row 8:")
        print(pascals_triangle(n=8))

    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
