"""Bamboo TA calculations for drawdown."""

# -*- coding: utf-8 -*-
# drawdown.py
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def drawdown(
    close: pd.Series,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Drawdown."""
    close = verify_series(close, 2)
    offset = get_offset(offset)

    if close is None:
        return None

    max_price = close.cummax()
    dd = max_price - close
    dd_pct = 1 - (close / max_price)

    with np.errstate(divide="ignore", invalid="ignore"):
        dd_log = np.log(max_price) - np.log(close)
    dd_log = dd_log.replace([np.inf, -np.inf], np.nan)

    columns = {
        "drawdown": dd,
        "drawdown_pct": dd_pct,
        "drawdown_log": dd_log,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )
    return result


drawdown.__doc__ = """
Name:
    Drawdown

Description:
    Calculates peak-to-trough drawdowns in absolute, percentage, and log space. The
        running maximum is used as the reference for each period.

Sources:
    Bamboo TA implementation in bamboo_ta.utility.drawdown. See Description and More info for
    background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    max_price = close.cummax()
    dd = max_price - close
    dd_pct = 1 - close / max_price
    dd_log = np.log(max_price) - np.log(close)
    dd_log = dd_log.replace([np.inf, -np.inf], np.nan)

Availability:
    Leading missing rows on the default reference input: 0
    (drawdown, drawdown_pct, drawdown_log).

Interpretation:
    Read drawdown alongside drawdown_pct on the same row. The individual fields are described
    below.

Parameters:
    - close (pandas.Series): Closing prices.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``drawdown``, ``drawdown_pct``, ``drawdown_log``.

Column meaning + practical usage:
    drawdown:
        Calculation in local variables: max_price - close
    drawdown_pct:
        Calculation in local variables: 1 - close / max_price
    drawdown_log:
        drawdown log (Drawdown). Access this field with result['drawdown_log'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['drawdown', 'drawdown_pct', 'drawdown_log']
    df[columns] = bta.drawdown(df['close'])

    # Method 2: Named result and individual column access
    result = bta.drawdown(df['close'])
    df['custom_drawdown'] = result['drawdown']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.drawdown(df['close']).add_prefix('drawdown_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.drawdown()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'drawdown']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("drawdown", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for drawdown."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["drawdown"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
