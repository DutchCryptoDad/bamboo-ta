"""Closed-bar bayesian change probability."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def bayesian_change_probability(
    close: pd.Series,
    length: int = 30,
    hazard: float = 0.02,
    noise: float = 0.02,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Bayesian posterior probability of one persistent mean shift versus a constant mean in Gaussian log returns. Average marginal likelihoods uniformly across split points. Each segment mean has a zero-centered normal prior with the observation noise scale."""
    length = core.count(length, 2)
    core.number(hazard, "hazard", True)
    core.number(noise, "noise", False)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(
        core.log(close).diff(), length, lambda x: core.change_odds(x, hazard, noise)
    )
    offset = get_offset(offset)
    result = core.output(result, close.index, "bayesian_change_probability", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


bayesian_change_probability.__doc__ = """
Name:
    Bayesian Change Probability

Description:
    Bayesian posterior probability of one persistent mean shift versus a constant mean in
    Gaussian log returns. Average marginal likelihoods uniformly across split points. Each
    segment mean has a zero-centered normal prior with the observation noise scale.

Sources:
    Gaussian conjugate marginal likelihood under one unknown change location.

Formula:
    For n observations z = log return / noise, let L = exp(sum(z)^2 / (2(n+1))) / sqrt(n+1).
    The Bayes factor B is the mean over splits of L(left)L(right)/L(full). Report hazard B /
    (1 - hazard + hazard B).

Availability:
    Requires 31 positive closes by default. Read at the current close. Undefined ratios remain
    missing before optional filling.

Interpretation:
    Read as a model-specific posterior between zero and one. The prior is fixed, without a
    run-length filter.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 30.
    - hazard (float): Prior probability of any change strictly between zero and one. Default is 0.02.
    - noise (float): Positive known log-return standard deviation. Default is 0.02.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: bayesian_change_probability on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    bayesian_change_probability:
        Read as a model-specific posterior between zero and one. The prior is fixed, without a
        run-length filter.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.bayesian_change_probability(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.bayesian_change_probability(length=32, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("bayesian_change_probability", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use the statistic as evidence of a change, then test on unseen periods.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(bayesian_change_probability)


if __name__ == "__main__":
    test()
