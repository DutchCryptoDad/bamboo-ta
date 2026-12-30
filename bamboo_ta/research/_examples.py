"""Small deterministic inputs for the public research APIs, without network or disk state."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def _moving_average(data: pd.DataFrame) -> pd.Series:
    return data.close.rolling(3).mean().rename("mean")


def example(name: str, alternate: bool = False) -> dict[str, Any]:
    """Build fresh keyword inputs for one documented research call."""
    n = 72 if alternate else 48
    idx = pd.date_range("2024-01-01", periods=n, freq="h", tz="UTC")
    t = np.arange(n)
    returns = pd.Series(0.002 + 0.015 * np.sin(t * 0.8), index=idx, name="return")
    assets = pd.DataFrame(
        {"first": returns, "second": 0.01 * np.cos(0.4 * t), "third": 0.007 * np.sin(0.2 * t)}
    )
    equity = 100 * (1 + returns).cumprod()
    data = pd.DataFrame(
        {"open": equity.shift().fillna(100), "close": equity, "volume": t + 5}, index=idx
    )
    data["high"] = data[["open", "close"]].max(axis=1) + 0.5
    data["low"] = data[["open", "close"]].min(axis=1) - 0.5
    buy = returns > 0.01
    sell = returns < -0.01
    signals = buy.astype(int) - sell.astype(int)
    weights = pd.Series([0.5, 0.3, 0.2], index=assets.columns)
    adjusted = 0.5 * weights + 0.5 / 3
    amount = 10 if not alternate else 12
    capital = 10000 if not alternate else 15000
    pnl = returns * capital
    kw: dict[str, Any] = {}

    def group(names: str, **kwargs: Any) -> None:
        if name in names.split():
            kw.update(kwargs)

    group(
        "historical_var expected_shortfall parametric_var cornish_fisher_var lower_partial_moment omega_ratio calmar_ratio gain_to_pain_ratio tail_ratio kappa_three martin_ratio pain_ratio longest_loss_streak deflated_sharpe probabilistic_sharpe minimum_track_record_length bootstrap_metric_interval",
        returns=returns,
    )
    group(
        "underwater_duration drawdown_episodes time_to_recovery conditional_drawdown_at_risk pain_index recovery_factor drawdown_frequency rolling_max_drawdown drawup drawdown_area average_drawdown_depth",
        equity=equity,
    )
    group("fixed_fractional_size", equity=capital, risk_fraction=0.01, entry=100, stop=95)
    group("volatility_target_size", equity=capital, price=100, realized_vol=0.3, target_vol=0.1)
    group("atr_risk_size", equity=capital, risk_fraction=0.01, atr=2.0)
    group("fractional_kelly_size", win_probability=0.54, payoff=1.5)
    group("risk_of_ruin_estimate", win_probability=0.55, capital_units=amount)
    group(
        "portfolio_heat",
        quantities=weights * amount,
        entries=weights * 100,
        stops=weights * 95,
        equity=capital,
    )
    group("leverage_cap", notional=30000, equity=capital)
    group("margin_utilization", used_margin=1000, equity=capital)
    group("liquidation_distance", mark=100, liquidation_price=80)
    group("contract_notional", quantity=amount, price=100)
    group("tick_value", tick_size=0.05, multiplier=amount)
    group("position_rounding", quantity=amount + 0.23, step=0.1)
    group(
        "bars_since_event event_debounce signal_cooldown signal_persistence signal_expiry value_when_event",
        condition=buy,
    )
    group("value_when_event", values=equity)
    group("hysteresis_state", values=returns, low=-0.01, high=0.01)
    group("alternating_events signal_to_position", signals=signals)
    group("signal_to_position", exit_event=sell)
    group("sequence_within_bars", first=buy, second=sell)
    group("event_confluence", data=assets > 0)
    group("resolve_signal_conflicts", buy=buy, sell=sell)
    group(
        "ohlcv_integrity duplicate_bar_conflicts resample_closed_ohlcv volume_bars dollar_bars range_bars prefix_invariance future_perturbation_check warmup_convergence",
        data=data,
    )
    group(
        "stale_price_runs price_tick_violations extreme_return_flags rolling_time_window",
        values=equity,
    )
    group("price_tick_violations", tick_size=0.01)
    group(
        "volume_unit_check",
        base_volume=data.volume,
        quote_volume=data.volume * equity,
        price=equity,
    )
    group(
        "missing_candle_intervals timestamp_jitter incomplete_candle_mask session_coverage data_freshness trading_calendar_mask session_boundary_flags bar_completion_ratio higher_timeframe_availability",
        index=idx,
    )
    group(
        "missing_candle_intervals timestamp_jitter incomplete_candle_mask session_coverage bar_completion_ratio",
        interval="1h",
    )
    group(
        "incomplete_candle_mask data_freshness bar_completion_ratio",
        as_of=idx[-1] + pd.Timedelta(minutes=30),
    )
    group("candle_revision_diff", original=data, revised=data.copy())
    group("resample_closed_ohlcv", interval="4h", source_interval="1h", as_of=idx[-1])
    group("align_asof_closed", values=equity.iloc[::4], index=idx)
    group("higher_timeframe_availability", interval="4h")
    group("rolling_time_window", window="4h")
    group("volume_bars", threshold=100.0)
    group("dollar_bars", threshold=10000.0)
    group("range_bars", threshold=2.5)
    group(
        "tick_imbalance_bars volume_imbalance_bars",
        prices=equity,
        sizes=data.volume,
        threshold=3 if name == "tick_imbalance_bars" else 45,
    )
    group("trading_calendar_mask", sessions=idx.normalize().unique())
    group("fee_ledger", notional=pnl, rate=0.001)
    group("funding_accrual", notional=equity, rates=returns * 0.01)
    group("borrow_cost", borrowed=capital, annual_rate=0.05, days=amount)
    group("execution_shortfall", quantity=amount, arrival=100, fill=100.25)
    group("spread_cost", quantity=amount, bid=99, ask=101)
    group("square_root_impact", quantity=amount, market_volume=10000, volatility=0.02)
    group("participation_rate", quantity=amount, market_volume=10000)
    group("break_even_move", entry_rate=0.001, exit_rate=0.002)
    group("turnover_cost", weights=weights, previous=adjusted, rate=0.001)
    group("capacity_estimate", market_volume=capital, participation=0.05)
    group("fill_ratio", requested=amount, filled=5)
    group("queue_wait_time", submitted=idx[:-1], executed=idx[1:])
    group(
        "prefix_invariance future_perturbation_check warmup_convergence",
        calculation=_moving_average,
    )
    group(
        "signal_availability_audit candle_confirmation_delay", observed=idx[:-1], available=idx[1:]
    )
    group("index_alignment_report", left=idx, right=idx[1:])
    group(
        "indicator_cache_key",
        name="sma",
        parameters={"length": amount},
        data=data[["volume"]],
        version="1",
    )
    group("signal_replay_diff", expected=signals, actual=signals.copy())
    group("stale_feature_mask", decision=idx[1:], observed=idx[:-1], max_age="2h")
    group("same_bar_order_ambiguity", high=data.high, low=data.low, stop=99.0, target=101.0)
    group(
        "parameter_alias_audit", parameters={"n": amount, "length": amount}, aliases={"n": "length"}
    )
    group(
        "pipeline_dependency_check",
        dependencies={"fast": [], "slow": [], "signal": ["fast", "slow"]},
    )
    group(
        "trade_expectancy profit_factor payoff_ratio trade_win_rate r_multiple_distribution consecutive_trade_runs",
        pnl=pnl,
    )
    group(
        "maximum_adverse_excursion maximum_favorable_excursion trade_capture_ratio",
        prices=equity,
        entry=100.0,
    )
    group("trade_duration_summary", opened=idx[:-1], closed=idx[1:])
    group("r_multiple_distribution", risk=equity)
    group("exposure_time", positions=signals)
    group(
        "trade_cost_attribution",
        gross=pnl,
        fees=equity * 0.001,
        slippage=equity * 0.0001,
        funding=returns,
    )
    group("purged_time_split", starts=idx[:-1], ends=idx[1:], test_start=idx[8], test_end=idx[16])
    group("embargo_mask", index=idx, test_end=idx[15], bars=3)
    group("walk_forward_windows", n=n, train=24, test=8)
    group("block_bootstrap_indices", n=n, block=4, replicates=10)
    group("deflated_sharpe", trials=10, sharpe_std=0.1)
    group("backtest_overfitting_probability", data=assets)
    group("multiple_testing_fdr", pvalues=weights / 10)
    group("parameter_stability_map", data=assets.iloc[:6])
    group("out_of_sample_decay", in_sample=0.4, out_of_sample=0.1)
    group("rolling_covariance shrinkage_covariance", data=assets)
    group(
        "marginal_risk_contribution equal_risk_weights inverse_volatility_weights minimum_variance_weights diversification_ratio",
        covariance=assets.cov(),
    )
    group(
        "marginal_risk_contribution diversification_ratio effective_number_of_bets portfolio_turnover drifted_weights portfolio_factor_exposure stress_scenario_pnl",
        weights=weights,
    )
    group("portfolio_turnover", previous=adjusted)
    group("drifted_weights", returns=assets.iloc[-1])
    group("portfolio_factor_exposure", loadings=assets.iloc[:4].T)
    group("stress_scenario_pnl", scenarios=assets.iloc[:3], equity=capital)
    if not kw:
        raise KeyError(name)
    return kw
