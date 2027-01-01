"""Bamboo TA calculations for psychological line."""

# -*- coding: utf-8 -*-
# psychological_line.py
import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def psychological_line(
    close: pd.Series,
    length: int = 12,
    scalar: float = 100.0,
    drift: int = 1,
    open_: pd.Series | None = None,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Psychological Line (PSL)."""
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    diff: pd.Series
    if open_ is not None:
        open_ = verify_series(open_, length)
        if open_ is None:
            return None
        diff = np.sign(close - open_)
    else:
        diff = np.sign(close.diff(drift))

    diff = diff.fillna(0.0)
    diff = diff.where(diff > 0, 0.0)

    psl = scalar * diff.rolling(window=length).sum() / length

    name = "psl"
    if prefix:
        name = f"{prefix}_{name}"
    psl.name = name

    fill_value = resolve_fillna(fillna)
    psl = apply_offset_and_fill(psl, offset=offset, fillna=fill_value)
    return psl


psychological_line.__doc__ = """
Name:
    Psychological Line (PSL)

Description:
    Measures the percentage of bullish bars in a rolling window. By default, a
    bar is bullish when close rises versus ``drift`` bars earlier. When ``open_``
    is supplied, a bar is bullish when close is above that bar's open. Values
    range from 0 to ``scalar``; higher values indicate more frequent advances.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.psychological_line. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    diff = np.sign(close - open_)
    diff = np.sign(close.diff(drift))
    diff = diff.fillna(0.0)
    diff = diff.where(diff > 0, 0.0)
    psl = scalar * diff.rolling(window=length).sum() / length
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 11 leading missing rows.

Interpretation:
    Track changes in psl between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pd.Series): Closing prices.
    - length (int): Rolling observation window. Default is 12.
    - scalar (float): Output scale. Default is 100.0.
    - drift (int): Close-to-close comparison lag when ``open_`` is omitted. Default is 1.
    - open_ (pd.Series | None): Optional opening prices used for intrabar comparisons.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive.
    - prefix (str): Optional prefix for the output name.

Returns:
    pd.Series: Psychological Line values named ``psl`` (or ``{prefix}_psl``).

Column meaning + practical usage:
    psl:
        Percentage of positive comparisons in the window at scale 100. Ties count as zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df['psl'] = bta.psychological_line(df['close'], length=12)

    # Method 2: Named result and custom column
    result = bta.psychological_line(df['close'], length=12)
    df['custom_psychological_line'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.psychological_line(df['close'], length=12).rename('psychological_line_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'psl']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.psychological_line()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("psychological_line", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Common Psychological Line definition: percentage of advancing periods in a lookback window.
"""


def test():
    """Run psychological_line through the shared indicator harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["psychological_line"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
