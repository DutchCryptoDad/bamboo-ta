"""Bamboo TA calculations for symmetric triangle."""

# -*- coding: utf-8 -*-
# symmetric_triangle.py

import pandas as pd
import numpy as np
import math


def symmetric_triangle(n: int = 4, weighted: bool = False) -> pd.DataFrame:
    """Symmetric Triangle."""
    # Input validation
    if not isinstance(n, int) or n < 2:
        raise ValueError("n must be an integer greater than or equal to 2")

    # Ensure n is positive
    n = int(abs(n))

    # Calculate the symmetric triangle
    triangle = None
    if n == 2:
        triangle = [1, 1]
    elif n > 2:
        if n % 2 == 0:  # Even n
            front = [i + 1 for i in range(0, math.floor(n / 2))]
            triangle = front + front[::-1]
        else:  # Odd n
            front = [i + 1 for i in range(0, math.floor(0.5 * (n + 1)))]
            triangle = front.copy()
            front.pop()
            triangle += front[::-1]

    # Convert to numpy array for consistency
    triangle = np.array(triangle)

    # Prepare result
    result = pd.DataFrame()

    # Return weighted version if requested
    if weighted:
        triangle_sum = np.sum(triangle)
        triangle_weights = triangle / triangle_sum
        result.loc[:, "symtri_weights"] = triangle_weights
    else:
        result.loc[:, "symtri"] = triangle

    return result


symmetric_triangle.__doc__ = """
Name:
    Symmetric Triangle

Description:
    Generates a symmetric triangular array of values, optionally weighted.
        The Symmetric Triangle is an array where values increase from both ends towards
        the middle. For even values of n, the middle two values are equal. For odd values
        of n, there is a single peak in the middle.

Sources:
    Bamboo TA implementation in bamboo_ta.utility.symmetric_triangle. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    n = int(abs(n))
    front = [i + 1 for i in range(0, math.floor(n / 2))]
    triangle = front + front[::-1]
    front = [i + 1 for i in range(0, math.floor(0.5 * (n + 1)))]
    triangle = np.array(triangle)
    triangle_sum = np.sum(triangle)
    triangle_weights = triangle / triangle_sum

Availability:
    Leading missing rows on the default reference input: 0
    (symtri).

Interpretation:
    Use symtri as the Symmetric Triangle output. Compare consecutive valid observations on the
    original candle index.

Parameters:
    - n (int): Used in n < 2. Default is 4.
    - weighted (bool): Enable the weighted option when true. Default is False.

Returns:
    pd.DataFrame: Columns ``symtri``.

Column meaning + practical usage:
    symtri:
        Use symtri as the Symmetric Triangle output. Compare consecutive valid observations on
        the original candle index.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return the standalone analysis table
    result = bta.symmetric_triangle()

    # Method 2: Access an individual output
    result = bta.symmetric_triangle()
    primary = result['symtri']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

    # Method 3: Call through the pandas accessor
    result = df.bta.symmetric_triangle()

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("symmetric_triangle", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the symmetric_triangle indicator.

    This function tests the symmetric_triangle function with various parameters
    and displays the results to the console.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Create test cases
        print("Symmetric Triangle n=4:")
        print(symmetric_triangle(n=4))

        print("\nSymmetric Triangle n=4 (weighted):")
        print(symmetric_triangle(n=4, weighted=True))

        print("\nSymmetric Triangle n=5:")
        print(symmetric_triangle(n=5))

        print("\nSymmetric Triangle n=5 (weighted):")
        print(symmetric_triangle(n=5, weighted=True))

    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
