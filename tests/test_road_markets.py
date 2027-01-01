"""Independent regression, dependence and constituent-level breadth checks."""

from itertools import groupby

import numpy as np
import pandas as pd
import pytest
from scipy import stats

import bamboo_ta as bta


def prices():
    returns = np.random.default_rng(312).normal(0.001, 0.02, (104, 7))
    return pd.DataFrame(
        100 * (1 + returns).cumprod(axis=0),
        index=pd.date_range("2020-04-01", periods=len(returns), tz="UTC"),
    )


def close_enough(actual, expected):
    np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-9, equal_nan=True)


@pytest.mark.parametrize("length", [15, 30])
def test_dependence_on_trailing_returns(length):
    panel = prices()
    left, right = panel[0], panel[1]
    a, b = (np.diff(s) / s.to_numpy()[:-1] for s in (left, right))
    x, y = a[-length:], b[-length:]
    fit = stats.linregress(y, x)
    low = y <= np.percentile(y, 10)
    expected = {
        "rolling_pearson": stats.pearsonr(x, y).statistic,
        "rolling_spearman": stats.spearmanr(x, y).statistic,
        "rolling_kendall": stats.kendalltau(x, y).statistic,
        "rolling_beta": fit.slope,
        "downside_beta": stats.linregress(y[y < 0], x[y < 0]).slope,
        "upside_beta": stats.linregress(y[y > 0], x[y > 0]).slope,
        "rolling_alpha": fit.intercept,
        "tracking_error": np.std(x - y, ddof=1),
        "information_ratio": np.mean(x - y) / np.std(x - y, ddof=1),
        "lead_lag_correlation": np.corrcoef(x, b[-length - 1 : -1])[0, 1],
        "tail_dependence": np.mean(x[low] <= np.percentile(x, 10)),
        "rolling_cosine_similarity": np.dot(x, y) / (np.linalg.norm(x) * np.linalg.norm(y)),
    }
    for name, value in expected.items():
        result = getattr(bta, name)(left, right, length=length)
        assert result.index.equals(left.index)
        close_enough(result.iloc[-1], value)


@pytest.mark.parametrize("length", [15, 30])
def test_pair_regression_and_residual_df(length):
    prices_pair = prices()
    left, right = prices_pair[0], prices_pair[1]
    a, b = left.to_numpy(), right.to_numpy()

    def fit(stop):
        x = b[stop - length : stop]
        y = a[stop - length : stop]
        design = np.column_stack([np.ones(length), x])
        coeff = np.linalg.lstsq(design, y, rcond=None)[0]
        return coeff[1], y - design @ coeff

    beta, residual = fit(len(a))
    slopes = [fit(i)[0] for i in range(len(a) - length + 1, len(a) + 1)]
    delta = np.diff(residual)
    previous = residual[:-1, None]
    coeff = np.linalg.lstsq(previous, delta, rcond=None)[0]
    se = np.linalg.norm(delta - previous @ coeff) / np.sqrt(length - 2) / np.linalg.norm(previous)
    ratios = a / b
    z = []
    for end in range(length, len(a) + 1):
        window = np.log(ratios[end - length : end])
        z.append(stats.zscore(window, ddof=1)[-1])
    runs = [len(list(g)) for _, g in groupby(np.sign(z))]
    upper = z[-1] >= 2 and z[-2] < 2
    lower = z[-1] <= -2 and z[-2] > -2
    expected = {
        "rolling_hedge_ratio": beta,
        "hedged_spread_zscore": stats.zscore(residual, ddof=1)[-1],
        "engle_granger_test": coeff[0] / se,
        "spread_crossing_frequency": np.mean(np.diff(np.sign(z[-length - 1 :])) != 0),
        "spread_holding_time": runs[-1],
        "spread_divergence_events": int(upper) - int(lower),
        "hedge_ratio_instability": np.std(slopes, ddof=1),
        "relative_strength_line": 100 * ratios[-1] / ratios[-length - 1],
        "rolling_cointegration_residual": residual[-1],
    }
    for name, value in expected.items():
        close_enough(getattr(bta, name)(left, right, length=length).iloc[-1], value)
    close_enough(bta.price_ratio_spread(left, right), ratios)
    close_enough(bta.log_price_spread(left, right), np.log(ratios))
    # Information form with unit observation variance and unit prior variance.
    precision = 1.0
    estimate = 0.0
    for x, y in zip(b, a):
        prior = 1 / (1 / precision + 0.001)
        precision = prior + x * x
        estimate = (prior * estimate + x * y) / precision
    close_enough(bta.kalman_hedge_ratio(left, right).iloc[-1], estimate)


def test_constituent_counts_and_recursions():
    panel = prices()
    vol = panel**2
    levels = panel.to_numpy()
    r = levels[1:] / levels[:-1] - 1
    advance = (r > 0).sum(axis=1)
    net = 2 * advance - panel.shape[1]

    def ew(values, n):
        series = [values[0]]
        for x in values[1:]:
            series.append(series[-1] + (x - series[-1]) * 2 / (n + 1))
        return np.array(series)

    osc = ew(net, 19) - ew(net, 39)
    prior = levels[-21:-1]
    highs = (levels[-1] > prior.max(axis=0)).sum()
    lows = (levels[-1] < prior.min(axis=0)).sum()
    direction = np.sign(r[-20:].sum())
    participation = np.sign(net[-20:].sum())
    expected = {
        "advance_decline_line": net.sum(),
        "mcclellan_oscillator": osc[-1],
        "mcclellan_summation_index": osc.sum(),
        "new_high_low_index": 100 * highs / (highs + lows) if highs + lows else np.nan,
        "percent_above_average": 100 * np.mean(levels[-1] > levels[-20:].mean(axis=0)),
        "breadth_thrust": ew(advance / panel.shape[1], 10)[-1],
        "absolute_breadth_index": abs(net[-1]),
        "cross_sectional_dispersion": np.std(r[-1], ddof=1),
        "equal_weight_return": np.mean(r[-1]),
        "breadth_divergence": direction if direction * participation < 0 else 0,
        "median_constituent_return": np.median(r[-1]),
    }
    for name, value in expected.items():
        close_enough(getattr(bta, name)(panel).iloc[-1], value)
    up = r[-1] > 0
    sizes = vol.iloc[-1].to_numpy()
    close_enough(bta.arms_index(panel, vol).iloc[-1], sizes[~up].mean() / sizes[up].mean())
    with pytest.raises(ValueError):
        bta.arms_index(panel, vol.iloc[:, ::-1])
    with pytest.raises(ValueError):
        bta.arms_index(panel, vol.iloc[::-1])


def test_external_market_cannot_expand_or_reorder_host_history():
    from bamboo_ta.strategy import IndicatorExecutionError

    panel = prices()
    host = panel[[0]].rename(columns={0: "close"})
    for wrong in [panel.iloc[::-1], panel.iloc[1:], panel.set_axis(panel.index.shift(1))]:
        with pytest.raises(ValueError, match="frame index"):
            host.bta.advance_decline_line(universe=wrong)
        pipeline = bta.IndicatorPipeline().add("advance_decline_line", universe=wrong)
        with pytest.raises(IndicatorExecutionError, match="frame index"):
            pipeline.run(host, show_progress=False)
    direct = bta.advance_decline_line(panel)
    pd.testing.assert_series_equal(host.bta.advance_decline_line(universe=panel), direct)
