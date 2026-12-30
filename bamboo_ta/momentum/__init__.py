# -*- coding: utf-8 -*-
# momentum/__init__.py

from .absolute_price_oscillator import absolute_price_oscillator
from .average_sentiment_oscillator import average_sentiment_oscillator
from .awesome_oscillator import awesome_oscillator
from .balance_of_power import balance_of_power
from .bias import bias
from .bias_ratio_arbiter_ratio import bias_ratio_arbiter_ratio
from .composite_index import composite_index
from .dahl_oscillator import dahl_oscillator
from .extreme_duration import extreme_duration
from .intraday_momentum_index import (
    intraday_momentum_index,
    intraday_momentum_index as calculate_intraday_momentum_index,
)
from .center_of_gravity import center_of_gravity
from .chande_forecast_oscillator import chande_forecast_oscillator
from .chande_momentum_oscillator import chande_momentum_oscillator
from .chaos_weighted_rsi import chaos_weighted_rsi
from .commodity_channel_index import commodity_channel_index
from .coppock_curve import coppock_curve
from .correlation_trend_indicator import correlation_trend_indicator
from .directional_movement import directional_movement
from .double_macd_x import double_macd_x
from .efficiency_ratio import efficiency_ratio
from .ehlers_fisher_stochastic_center_of_gravity import (
    ehlers_fisher_stochastic_center_of_gravity,
)
from .ehlers_ray_index import ehlers_ray_index
from .elliott_wave_oscillator import elliott_wave_oscillator
from .fisher_transform import fisher_transform
from .godmode import godmode
from .inertia import inertia
from .kaufmans_adaptive_moving_average import kaufmans_adaptive_moving_average
from .kdj import kdj
from .know_sure_thing import know_sure_thing
from .larry_williams_proxy_index import larry_williams_proxy_index
from .ma_streak import ma_streak
from .momentum import momentum
from .moving_average_convergence_divergence import (
    moving_average_convergence_divergence,
    macd,
)
from .moving_average_convergence_divergence_leader import macd_leader
from .moving_average_convergence_divergence_v import macd_v
from .momentum_divergence import momentum_divergence
from .percentage_price_oscillator import percentage_price_oscillator
from .percentage_volume_oscillator import percentage_volume_oscillator
from .percentile_mean_reversion import percentile_mean_reversion
from .pretty_good_oscillator import pretty_good_oscillator
from .price_change_sentiment_index import price_change_sentiment_index
from .psychological_line import psychological_line
from .qualitative_quantitative_estimation import qqe_mod
from .rate_of_change import rate_of_change
from .regression_slope_oscillator import regression_slope_oscillator
from .relative_momentum_index import relative_momentum_index
from .relative_strength_index import relative_strength_index
from .relative_strength_index_exponential import relative_strength_index_exponential
from .relative_vigor_index import relative_vigor_index
from .root_derivation_loop import root_derivation_loop
from .schaff_trend_cycle import schaff_trend_cycle
from .smi_ergodic_indicator import smi_ergodic_indicator
from .smoothed_rate_of_change import smoothed_rate_of_change
from .stochastic_momentum_index import stochastic_momentum_index
from .stochastic_momentum_index_mfi import stochastic_momentum_index_mfi
from .stochastic_rsi import stochastic_rsi
from .stochastics_oscillator import stochastics_oscillator
from .td_sequential import td_sequential
from .triple_exponential_average import triple_exponential_average
from .true_strength_index import true_strength_index
from .squeeze_momentum import squeeze_momentum
from .ttm_squeeze import ttm_squeeze
from .two_pole_oscillator import two_pole_oscillator
from .two_pole_oscillator_fixed import two_pole_oscillator_fixed
from .ultimate_oscillator import ultimate_oscillator
from .varadi_oscillator import varadi_oscillator
from .waddah_attar_explosion import waddah_attar_explosion
from .waddah_attar_explosion_atr import waddah_attar_explosion_atr
from .wave_trend import wave_trend
from .wave_trend_oscillator import wave_trend_oscillator
from .wick_pressure_score import wick_pressure_score
from .williams_r import williams_r
from .laguerre_rsi import laguerre_rsi
from .projection_oscillator import projection_oscillator
from .trix_histogram import trix_histogram
from .ttm_squeeze_pro import ttm_squeeze_pro
from .volume_weighted_macd import volume_weighted_macd

from .bounded_slope import bounded_slope
from .demarker import demarker
from .denoised_momentum import denoised_momentum
from .elemental_force import elemental_force
from .filtered_momentum import filtered_momentum
from .lbr_three_ten import lbr_three_ten
from .momentum_acceleration import momentum_acceleration
from .momentum_pinball import momentum_pinball
from .momentum_score import momentum_score
from .polychromatic_momentum import polychromatic_momentum
from .price_acceleration_momentum import price_acceleration_momentum
from .ravi_fx_fisher import ravi_fx_fisher
from .standardized_ma_difference import standardized_ma_difference

from .moving_average_contrarian_indicator import moving_average_contrarian_indicator
from .stochastic_trading_signals import stochastic_trading_signals
from .double_roc import double_roc
from .roc_screener import roc_screener
from .roc_alert import roc_alert
from .heartbeat_momentum import heartbeat_momentum
from .logistic_equation import logistic_equation

from .slow_stochastic_exits import slow_stochastic_exits
from .urika_relative_price import urika_relative_price
from .slope_vortex import slope_vortex
from .moving_average_divergence import moving_average_divergence
from .oscillating_snake import oscillating_snake
from .stochastic_distance import stochastic_distance
from .price_delta_signals import price_delta_signals
from .hull_spread_oscillator import hull_spread_oscillator

from .macd_as import macd_as
from .webbys_rsi import webbys_rsi
from .redk_relative_dual_roc import redk_relative_dual_roc
from .median_macd import median_macd
from .normalized_jurik_moving_average import normalized_jurik_moving_average
from .adaptive_price_zone_oscillator import adaptive_price_zone_oscillator
from .rsi_normalized_fisher import rsi_normalized_fisher
from .rsi_chop_filter import rsi_chop_filter
from .mean_deviation_detector import mean_deviation_detector
from .williams_pro_go import williams_pro_go
from .momentum_bias_index import momentum_bias_index

from .triple_smoothed_signals import triple_smoothed_signals
from .super_smoother_ma_oscillator import super_smoother_ma_oscillator
from .adaptive_connors_rsi import adaptive_connors_rsi
from .price_heat_meter import price_heat_meter
from .stochastic_candles import stochastic_candles
from .bias_and_sentiment_strength import bias_and_sentiment_strength
from .momentum_trail_oscillator import momentum_trail_oscillator
from .rsi_swing_indicator import rsi_swing_indicator
from .rsi_range_breakouts import rsi_range_breakouts
from .delta_rsi_oscillator import delta_rsi_oscillator

from .amazing_oscillator import amazing_oscillator

from .velocity_acceleration_jerk import velocity_acceleration_jerk

from .rsi_pullback_memory import rsi_pullback_memory

from .price_deviation_reversal import price_deviation_reversal

from .dual_rsi_smoother import dual_rsi_smoother

from .effective_velocity import effective_velocity

from .cyclic_exhaustion import cyclic_exhaustion

from .log_wilder_shift import log_wilder_shift

from .rolling_sharpe_oscillator import rolling_sharpe_oscillator

from .pivot_ema_separation import pivot_ema_separation

from .body_swing_oscillator import body_swing_oscillator

from .triple_momentum import triple_momentum

from .long_short_momentum import long_short_momentum

from .nested_rsi import nested_rsi

from .momentum_burst import momentum_burst

from .kijun_oscillator import kijun_oscillator

from .price_acceleration_convergence import price_acceleration_convergence

from .range_strength_oscillator import range_strength_oscillator

from .market_forecast_cluster import market_forecast_cluster

from .accelerator_oscillator_plus import accelerator_oscillator_plus

from .raschke_compass import raschke_compass

__all__ = [
    "raschke_compass",
    "accelerator_oscillator_plus",
    "market_forecast_cluster",
    "range_strength_oscillator",
    "price_acceleration_convergence",
    "kijun_oscillator",
    "momentum_burst",
    "nested_rsi",
    "long_short_momentum",
    "triple_momentum",
    "body_swing_oscillator",
    "pivot_ema_separation",
    "rolling_sharpe_oscillator",
    "log_wilder_shift",
    "cyclic_exhaustion",
    "effective_velocity",
    "dual_rsi_smoother",
    "price_deviation_reversal",
    "rsi_pullback_memory",
    "velocity_acceleration_jerk",
    "amazing_oscillator",
    "triple_smoothed_signals",
    "super_smoother_ma_oscillator",
    "adaptive_connors_rsi",
    "price_heat_meter",
    "stochastic_candles",
    "bias_and_sentiment_strength",
    "momentum_trail_oscillator",
    "rsi_swing_indicator",
    "rsi_range_breakouts",
    "delta_rsi_oscillator",
    "macd_as",
    "webbys_rsi",
    "redk_relative_dual_roc",
    "median_macd",
    "normalized_jurik_moving_average",
    "adaptive_price_zone_oscillator",
    "rsi_normalized_fisher",
    "rsi_chop_filter",
    "mean_deviation_detector",
    "williams_pro_go",
    "momentum_bias_index",
    "slow_stochastic_exits",
    "urika_relative_price",
    "slope_vortex",
    "moving_average_divergence",
    "oscillating_snake",
    "stochastic_distance",
    "price_delta_signals",
    "hull_spread_oscillator",
    "moving_average_contrarian_indicator",
    "stochastic_trading_signals",
    "double_roc",
    "roc_screener",
    "roc_alert",
    "heartbeat_momentum",
    "logistic_equation",
    "bounded_slope",
    "demarker",
    "denoised_momentum",
    "elemental_force",
    "filtered_momentum",
    "lbr_three_ten",
    "momentum_acceleration",
    "momentum_pinball",
    "momentum_score",
    "polychromatic_momentum",
    "price_acceleration_momentum",
    "ravi_fx_fisher",
    "standardized_ma_difference",
    "absolute_price_oscillator",
    "average_sentiment_oscillator",
    "awesome_oscillator",
    "balance_of_power",
    "bias",
    "bias_ratio_arbiter_ratio",
    "composite_index",
    "dahl_oscillator",
    "extreme_duration",
    "intraday_momentum_index",
    "calculate_intraday_momentum_index",
    "center_of_gravity",
    "chande_forecast_oscillator",
    "chande_momentum_oscillator",
    "chaos_weighted_rsi",
    "commodity_channel_index",
    "coppock_curve",
    "correlation_trend_indicator",
    "directional_movement",
    "double_macd_x",
    "efficiency_ratio",
    "ehlers_fisher_stochastic_center_of_gravity",
    "ehlers_ray_index",
    "elliott_wave_oscillator",
    "fisher_transform",
    "godmode",
    "inertia",
    "kaufmans_adaptive_moving_average",
    "kdj",
    "know_sure_thing",
    "larry_williams_proxy_index",
    "ma_streak",
    "momentum",
    "moving_average_convergence_divergence",
    "macd",
    "macd_leader",
    "macd_v",
    "momentum_divergence",
    "percentage_price_oscillator",
    "percentage_volume_oscillator",
    "percentile_mean_reversion",
    "pretty_good_oscillator",
    "price_change_sentiment_index",
    "psychological_line",
    "qqe_mod",
    "rate_of_change",
    "regression_slope_oscillator",
    "relative_momentum_index",
    "relative_strength_index",
    "relative_strength_index_exponential",
    "relative_vigor_index",
    "root_derivation_loop",
    "schaff_trend_cycle",
    "smi_ergodic_indicator",
    "smoothed_rate_of_change",
    "stochastic_momentum_index",
    "stochastic_momentum_index_mfi",
    "stochastic_rsi",
    "stochastics_oscillator",
    "td_sequential",
    "triple_exponential_average",
    "true_strength_index",
    "squeeze_momentum",
    "ttm_squeeze",
    "two_pole_oscillator",
    "two_pole_oscillator_fixed",
    "ultimate_oscillator",
    "varadi_oscillator",
    "waddah_attar_explosion",
    "waddah_attar_explosion_atr",
    "wave_trend",
    "wave_trend_oscillator",
    "wick_pressure_score",
    "williams_r",
    "laguerre_rsi",
    "projection_oscillator",
    "trix_histogram",
    "ttm_squeeze_pro",
    "volume_weighted_macd",
]
