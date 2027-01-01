"""Hand-derived examples for every Road to 1001 research function.

Use separate data from the generated guide and its regression hashes. Test ratios in
fractional units, positional event boundaries and adverse behavior explicitly.
"""

import math
from statistics import NormalDist

import numpy as np
import pandas as pd
import pytest

from bamboo_ta import research as r
from bamboo_ta.research._examples import example


def check(actual, expected):
    np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-9, equal_nan=True)


@pytest.mark.parametrize("name", r.__all__)
@pytest.mark.parametrize("alternate", [False, True])
def test_examples_are_repeatable_and_do_not_mutate(name, alternate):
    kwargs = example(name, alternate)
    copied = {
        key: val.copy(deep=True)
        for key, val in kwargs.items()
        if isinstance(val, (pd.Series, pd.DataFrame))
    }
    first = getattr(r, name)(**kwargs)
    for key, before in copied.items():
        assert before.equals(kwargs[key])
    again = r.run_many({"review": (name, example(name, alternate))})["review"]
    if isinstance(first, pd.DataFrame):
        pd.testing.assert_frame_equal(first, again, check_exact=True)
    elif isinstance(first, pd.Series):
        pd.testing.assert_series_equal(first, again, check_exact=True)
    elif isinstance(first, np.ndarray):
        np.testing.assert_array_equal(first, again)
    elif isinstance(first, pd.Index):
        pd.testing.assert_index_equal(first, again)
    else:
        assert first == again


def test_loss_quantiles_and_downside_ratios():
    returns = pd.Series([-0.2, -0.1, 0.1, 0.2])
    check(r.historical_var(returns, 0.75), 0.125)
    check(r.expected_shortfall(returns, 0.625), (0.2 + 0.05) / 1.5)
    check(r.parametric_var(returns, NormalDist().cdf(1)), math.sqrt(0.10 / 3))
    # Symmetric returns -> no skew. At z=sqrt(3), the kurtosis term vanishes.
    check(r.cornish_fisher_var(returns, NormalDist().cdf(math.sqrt(3))), math.sqrt(0.10))
    check(r.lower_partial_moment(returns), 0.05 / 4)
    check(r.omega_ratio(returns, 0.05), 0.2 / 0.4)
    check(r.gain_to_pain_ratio(returns), 0.0)
    check(r.tail_ratio(returns), 1.0)
    check(r.kappa_three(returns + 0.01, 0.01), 0.0)
    check(r.kappa_three(pd.Series([-0.1, 0.3])), 0.1 / (0.001 / 2) ** (1 / 3))
    for fn in r.calmar_ratio, r.pain_ratio, r.martin_ratio:
        assert math.isnan(fn(pd.Series([0.1, 0.2])))
    # NAV path starts at 1, then .75, .75, 1.5.
    ret = pd.Series([-0.25, 0, 1.0])
    check(r.calmar_ratio(ret, periods=3), 2)
    check(r.pain_ratio(ret, periods=3), 3)
    check(r.martin_ratio(ret, periods=3), 0.5 / math.sqrt(0.125 / 3))


def test_drawdowns_and_open_recovery():
    equity = pd.Series([10.0, 10.0, 8.0, 9.0, 10.0, 12.0, 6.0])
    check(r.underwater_duration(equity), [0, 0, 1, 2, 0, 0, 1])
    check(r.drawdown_episodes(equity), [[1, 2, 4, 0.2], [5, 6, np.nan, 0.5]])
    check(r.time_to_recovery(equity), [2, np.nan])
    check(r.conditional_drawdown_at_risk(equity, 5 / 7), 0.35)
    check(r.pain_index(equity), 0.8 / 7)
    check(r.recovery_factor(equity), -4 / 6)
    check(r.drawdown_frequency(equity), 2 / 6)
    check(r.rolling_max_drawdown(equity, 3), [np.nan, np.nan, 0.2, 0.2, 0, 0, 0.5])
    check(r.drawup(equity), [0, 0, 0, 0.125, 0.25, 0.5, 0])
    check(r.drawdown_area(equity), 0.8)
    check(r.average_drawdown_depth(equity), 0.35)
    assert r.longest_loss_streak(pd.Series([-1, -1, 0, -1])) == 2


def test_sizing_on_linear_contracts():
    check(r.fixed_fractional_size(10_000, 0.02, 100, 95, 2), 20)
    check(r.volatility_target_size(100, 10, 0.05, 0.1, 1.5), 15)
    check(r.atr_risk_size(500, 0.1, 2.5), 10)
    check(r.fractional_kelly_size(0.5, 2.0), 0.125)
    check(r.risk_of_ruin_estimate(0.75, 3), 1 / 27)
    assert r.risk_of_ruin_estimate(0.5, 3) == 1
    check(r.portfolio_heat(pd.Series([1, -3]), pd.Series([10, 20]), pd.Series([9, 22]), 100), 0.07)
    check(r.leverage_cap(-1000, 200, 2), -400)
    check(r.margin_utilization(50, 200), 0.25)
    check(r.liquidation_distance(100, 125, -1), 0.25)
    check(r.contract_notional(-3, 100, 5), -1500)
    check(r.tick_value(0.1, 10, 2), 2)
    check(r.position_rounding(-0.39, 0.1), -0.3)
    assert r.position_rounding(0.03, 0.01, 0.05) == 0
    with pytest.raises(ValueError):
        r.fixed_fractional_size(500, 0.1, 2, 2)


def test_signal_timing_disagreement_and_duplicate_labels():
    hit = pd.Series([0, 1, 1, 1, 0, 1], index=[0, 0, 1, 1, 2, 2], dtype="Float64")
    reverse = 1 - hit
    values = pd.Series([2, 4, np.nan, 8, 7, 3], index=hit.index)
    check(r.bars_since_event(hit), [np.nan, 0, 0, 0, 1, 0])
    check(r.value_when_event(hit, values, 1), [np.nan, np.nan, 4, np.nan, np.nan, 8])
    check(r.event_debounce(hit), [0, 1, 0, 0, 0, 1])
    check(r.signal_cooldown(hit), [0, 1, 0, 1, 0, 1])
    check(r.signal_persistence(hit), [0, 0, 1, 1, 0, 0])
    check(r.signal_expiry(hit, 2), [0, 1, 1, 1, 1, 1])
    check(r.sequence_within_bars(hit, reverse), [0, 0, 0, 0, 1, 0])
    check(r.event_confluence(pd.DataFrame({"a": hit, "b": reverse})), [0] * 6)
    check(r.resolve_signal_conflicts(hit, reverse), [-1, 1, 1, 1, -1, 1])
    check(r.resolve_signal_conflicts(hit, hit), [0] * 6)
    check(r.hysteresis_state(pd.Series([1, 2, 1, 0, 1]), 0, 2), [0, 1, 1, 0, 0])
    x = pd.Series([1, 0, 1, -1, -1, 1])
    check(r.alternating_events(x), [1, 0, 0, -1, 0, 1])
    check(r.signal_to_position(x, pd.Series([0, 0, 1, 0, 0, 1])), [0, 1, 1, 0, -1, -1])
    with pytest.raises(ValueError):
        r.signal_cooldown(pd.Series([True, pd.NA]))
    with pytest.raises(ValueError):
        r.sequence_within_bars(hit, reverse.reset_index(drop=True))


def candles():
    index = pd.date_range("2020-03-15", periods=6, freq="h", tz="UTC")
    return pd.DataFrame(
        {
            "open": [1, 2, 3, 2, 4, 5],
            "high": [2, 3, 3, 4, 5, 7],
            "low": [1, 2, 2, 2, 4, 5],
            "close": [2, 3, 2, 4, 5, 6],
            "volume": [2, 2, 1, 1, 3, 1],
        },
        index=index,
    )


def test_quality_at_candle_boundaries():
    x = candles()
    idx = x.index
    assert not r.ohlcv_integrity(x).to_numpy().any()
    assert r.ohlcv_integrity(x.assign(high=0)).bad_range.all()
    assert r.missing_candle_intervals(idx.delete(3), "1h").equals(idx[[3]])
    repeated = pd.concat([x, x.iloc[[0]].assign(close=1)])
    check(r.duplicate_bar_conflicts(repeated), [1, 0, 0, 0, 0, 0, 1])
    check(r.stale_price_runs(pd.Series([1, 1, 1, 2])), [0, 0, 1, 0])
    check(r.timestamp_jitter(idx.delete(2), "1h"), [np.nan, 0, 3600, 0, 0])
    check(r.incomplete_candle_mask(idx, "1h", idx[3]), [0, 0, 0, 1, 1, 1])
    check(r.price_tick_violations(x.close, 2), [0, 1, 0, 0, 1, 0])
    check(r.volume_unit_check(x.volume, x.close * x.volume, x.close), [0] * 6)
    check(r.extreme_return_flags(pd.Series([1, 1, 1, 2]), 2), [0, 0, 0, 1])
    check(r.session_coverage(idx, "1h"), [0.25])
    check(r.data_freshness(idx, idx[2] + pd.Timedelta(seconds=7)), 7)
    check(
        r.bar_completion_ratio(idx, "1h", idx[2] + pd.Timedelta(minutes=30)), [1, 1, 0.5, 0, 0, 0]
    )
    changed = r.candle_revision_diff(x, repeated.iloc[:-1].assign(volume=3))
    assert changed.sum().sum() == 5
    assert r.candle_revision_diff(x, x.iloc[:-1]).iloc[-1].all()


def test_no_future_or_incomplete_aggregate():
    x = candles()
    idx = x.index
    result = r.resample_closed_ohlcv(x, "2h", "1h", idx[-1])
    check(result, [[1, 3, 1, 3, 4], [3, 4, 2, 4, 2]])
    assert result.index.equals(idx[[2, 4]])
    check(r.align_asof_closed(result.close, idx), [np.nan, np.nan, 3, 3, 4, 4])
    assert r.higher_timeframe_availability(idx[:4], "2h").equals(idx[[2, 2, 4, 4]])
    check(r.rolling_time_window(x.close, "2h")["mean"], [2, 2.5, 2.5, 3, 4.5, 5.5])
    assert r.volume_bars(x, 4).index.equals(idx[[1, 4]])
    assert r.dollar_bars(x, 10).index.equals(idx[[1, 4]])
    assert r.range_bars(x, 2).index.equals(idx[[1, 3, 5]])
    assert r.tick_imbalance_bars(x.close, x.volume, 2).index.equals(idx[[4]])
    assert r.volume_imbalance_bars(x.close, x.volume, 3).index.equals(idx[[4]])
    check(r.trading_calendar_mask(idx, idx[[0]]), [1] * 6)
    check(r.session_boundary_flags(idx), [1, 0, 0, 0, 0, 0])
    assert len(r.resample_closed_ohlcv(x.drop(idx[1]), "2h", "1h", idx[-1])) == 1


def test_linear_execution_costs():
    x = pd.Series([100.0, -200.0])
    check(r.fee_ledger(x, 0.01), [[1, 1], [2, 3]])
    check(r.funding_accrual(x, pd.Series([0.02, 0.01])), [2, -2])
    check(r.borrow_cost(100, 0.1, 36.5), 1)
    check(r.execution_shortfall(-5, 100, 99, 1), 6)
    check(r.spread_cost(5, 99, 101), 5)
    check(r.square_root_impact(25, 100, 0.1), 0.05)
    check(r.participation_rate(-5, 50), 0.1)
    check(r.break_even_move(0.01, 0.01), 2 / 99)
    check(r.turnover_cost(x, -x, 0.01), 6)
    check(r.capacity_estimate(100, 0.1), 10)
    check(r.fill_ratio(10, 9), 0.9)
    idx = candles().index
    check(r.queue_wait_time(idx[:-1], idx[1:]), [3600] * 5)


def test_time_audits_and_dependency_order():
    x = candles()
    idx = x.index

    def future(data):
        return data.close.shift(-1)

    def delayed(data):
        return data.close.rolling(2).mean()

    assert r.prefix_invariance(x, delayed).all()
    assert not r.prefix_invariance(x, future).iloc[:-1].any()
    assert r.future_perturbation_check(x, delayed).all()
    assert not r.future_perturbation_check(x, future).any()
    check(r.warmup_convergence(x, delayed), [0, 1, 1, 1, 1, 1])
    check(r.signal_availability_audit(idx[:-1], idx[1:]), [1] * 5)
    check(r.candle_confirmation_delay(idx[1:], idx[:-1]), [-3600] * 5)
    check(r.stale_feature_mask(idx[1:], idx[:-1], "1h"), [0] * 5)
    assert r.index_alignment_report(idx, idx[1:]) == {
        "equal": False,
        "left_only": 1,
        "right_only": 0,
        "left_duplicates": 0,
        "right_duplicates": 0,
    }
    key = r.indicator_cache_key("f", {"a": 1, "b": 2}, x, "v")
    assert len(key) == 64 and key == r.indicator_cache_key("f", {"b": 2, "a": 1}, x.copy(), "v")
    assert key != r.indicator_cache_key("f", {"a": 1, "b": 2}, x * 2, "v")
    assert key != r.indicator_cache_key("f", {"a": 1, "b": 2}, x, "v2")
    check(r.signal_replay_diff(x.close, x.open), [[2, 1], [3, 2], [2, 3], [4, 2], [5, 4], [6, 5]])
    check(r.same_bar_order_ambiguity(x.high, x.low, 2, 4), [0, 0, 0, 1, 0, 0])
    assert r.parameter_alias_audit({"p": 3, "length": 3}, {"p": "length"}) == {"length": 3}
    with pytest.raises(ValueError):
        r.parameter_alias_audit({"p": 3, "length": 2}, {"p": "length"})
    assert r.pipeline_dependency_check({"b": ["a"], "a": []}) == ["a", "b"]
    with pytest.raises(ValueError):
        r.pipeline_dependency_check({"b": ["a"], "a": ["b"]})


def test_trade_accounting():
    pnl = pd.Series([2, 4, 0, -1, -1.0])
    check(r.trade_expectancy(pnl), 0.8)
    check(r.profit_factor(pnl), 3.0)
    check(r.payoff_ratio(pnl), 3.0)
    check(r.trade_win_rate(pnl), 0.4)
    path = pd.Series([100.0, 90, 110, 95])
    check(r.maximum_adverse_excursion(path, 100), 0.10)
    check(r.maximum_favorable_excursion(path, 100, -1), 0.10)
    check(r.trade_capture_ratio(path, 100, -1), 0.5)
    idx = candles().index
    check(r.trade_duration_summary(idx[:2], idx[[1, 4]]), [3600, 7200, 7200, 10800])
    check(r.r_multiple_distribution(pnl, pd.Series([1.0, 2.0, 3.0, 1.0, 2.0])), [2, 2, 0, -1, -0.5])
    check(r.consecutive_trade_runs(pnl), [1, 2, 0, -1, -2])
    check(r.exposure_time(pd.Series([0, 0, 1, -1])), 0.5)
    check(r.trade_cost_attribution(path, path * 0.01, path * 0.02, -path * 0.01).net, path * 0.98)


def test_purging_and_bootstrap():
    idx = candles().index
    split = r.purged_time_split(idx[:-1], idx[1:], idx[2], idx[2])
    check(split.train, [1, 0, 0, 0, 1])
    check(split.purged, [0, 1, 0, 1, 0])
    check(r.embargo_mask(idx, idx[2], 2), [0, 0, 0, 1, 1, 0])
    check(r.walk_forward_windows(9, 3, 2, 1), [[0, 3, 4, 6], [2, 5, 6, 8]])
    bootstrap = r.block_bootstrap_indices(6, 3, 12)
    assert bootstrap.shape == (12, 6)
    assert (np.diff(bootstrap.reshape(-1, 3), axis=1) % 6 == 1).all()
    check(r.bootstrap_metric_interval(pd.Series([1, 2, 3]), 3), [2, 2])


def test_selection_statistics():
    returns = pd.Series([0.0, 1.0, 0.0, 1.0])
    # Mean 1/2, standard deviation sqrt(1/3), skew 0 and excess kurtosis -6.
    # Per-observation Sharpe std factor is sqrt(1 - 3/4) = 1/2.
    check(r.probabilistic_sharpe(returns), NormalDist().cdf(3))
    check(r.deflated_sharpe(returns, 2, 0), NormalDist().cdf(3))
    assert r.minimum_track_record_length(returns) == 2
    assert np.isinf(r.minimum_track_record_length(returns, 1))
    adverse = pd.DataFrame({"first": [1, 1, 0, 0], "second": [0, 0, 1, 1]})
    check(r.backtest_overfitting_probability(adverse, 2), 1)
    check(r.backtest_overfitting_probability(adverse.assign(first=2), 2), 0)
    check(
        r.multiple_testing_fdr(pd.Series([0.03, 0.01, 0.5, 0.04])), [0.16 / 3, 0.04, 0.5, 0.16 / 3]
    )
    check(r.parameter_stability_map(pd.DataFrame([[2, 1], [1, 1]])), [[1, 1 / 3], [1 / 3, 1 / 3]])
    check(r.out_of_sample_decay(0.3, 0.2), 1 / 3)


def test_portfolio_identities():
    w = pd.Series([0.5, 0.5], index=["a", "b"])
    cov = pd.DataFrame(np.diag([1.0, 4.0]), index=w.index, columns=w.index)
    paths = pd.DataFrame({"a": [1, 2, 3], "b": [2, 4, 6]})
    check(r.rolling_covariance(paths, 3).iloc[-2:], [[1, 2], [2, 4]])
    check(r.shrinkage_covariance(paths, 0.25), [[1, 1.5], [1.5, 4]])
    check(r.marginal_risk_contribution(w, cov), np.array([0.5, 2]) / math.sqrt(1.25))
    check(r.equal_risk_weights(cov), [2 / 3, 1 / 3])
    check(r.inverse_volatility_weights(cov), [2 / 3, 1 / 3])
    check(r.minimum_variance_weights(cov), [0.8, 0.2])
    check(r.diversification_ratio(w, cov), 1.5 / math.sqrt(1.25))
    check(r.effective_number_of_bets(w), 2.0)
    check(r.portfolio_turnover(w, pd.Series([0, 1], index=w.index)), 0.5)
    check(r.drifted_weights(w, pd.Series([1, 0], index=w.index)), [2 / 3, 1 / 3])
    check(r.portfolio_factor_exposure(w, paths.T), [1.5, 3, 4.5])
    check(r.stress_scenario_pnl(w, paths * 0.01, 100), [1.5, 3, 4.5])
    with pytest.raises(ValueError):
        r.stress_scenario_pnl(w.iloc[::-1], paths, 100)
    with pytest.raises(ValueError):
        r.equal_risk_weights(cov * 0)


@pytest.mark.parametrize("metric", ["mean", "median"])
@pytest.mark.parametrize("block", [1, 3, 7])
def test_bootstrap_interval_against_circular_resampling(metric, block):
    """Check both reducers, including a partial final block, without NumPy reducers."""
    from statistics import fmean, median

    values = [0.2, -0.5, 0.1, 0.7, 0.15, 0.02, -0.04]
    n = len(values)
    rng = np.random.default_rng(42)
    reducer = fmean if metric == "mean" else median
    estimates = []
    for _ in range(101):
        sample = []
        while len(sample) < n:
            start = int(rng.integers(n))
            sample.extend((values + values)[start : start + block])
        estimates.append(reducer(sample[:n]))
    estimates.sort()
    result = r.bootstrap_metric_interval(pd.Series(values), block, 101, 0.8, 42, metric)
    assert list(result.index) == ["low", "high"]
    assert result.name == metric
    np.testing.assert_allclose(result, [estimates[10], estimates[90]], atol=1e-12, rtol=0)
