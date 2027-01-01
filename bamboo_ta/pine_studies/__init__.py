"""Closed-bar calculation profiles from Pine studies."""

from .aegis_power_candles import aegis_power_candles
from .aegis_prime_flow import aegis_prime_flow
from .atr_expansion_direction import atr_expansion_direction
from .atr_tail_bands import atr_tail_bands
from .aura_squeeze import aura_squeeze
from .aura_volume_delta import aura_volume_delta
from .average_proportional_capital import average_proportional_capital
from .bandwidth_expansion_state import bandwidth_expansion_state
from .bang_for_buck import bang_for_buck
from .bull_bear_strength import bull_bear_strength
from .buy_hold_entry_filter import buy_hold_entry_filter
from .candle_scale_comparison import candle_scale_comparison
from .cdc_rsi_divergences import cdc_rsi_divergences
from .close_floor_position_size import close_floor_position_size
from .close_location_pressure import close_location_pressure
from .close_trend_stochastic import close_trend_stochastic
from .coefficient_variation_bands import coefficient_variation_bands
from .compact_range_breakout import compact_range_breakout
from .crash_finder import crash_finder
from .days_drop import days_drop
from .deltalex import deltalex
from .dema_rsi import dema_rsi
from .dip_buyer_levels import dip_buyer_levels
from .directional_candle_streaks import directional_candle_streaks
from .doda_stochastic import doda_stochastic
from .dominant_directional_atr import dominant_directional_atr
from .donchian_extreme_age import donchian_extreme_age
from .double_donchian_pullback import double_donchian_pullback
from .dual_center_squeeze import dual_center_squeeze
from .edward_dynamic_channel import edward_dynamic_channel
from .ema_deviation_breaks import ema_deviation_breaks
from .engulfing_band_trend import engulfing_band_trend
from .engulfing_strength import engulfing_strength
from .fibonacci_ghost_cloud import fibonacci_ghost_cloud
from .fibonacci_wick_rejection import fibonacci_wick_rejection
from .fractal_extension_anchors import fractal_extension_anchors
from .full_candle_ema_cross import full_candle_ema_cross
from .gamma_inspired_walls import gamma_inspired_walls
from .gedhusek_trend_fibonacci import gedhusek_trend_fibonacci
from .harkat_momentum import harkat_momentum
from .hhv_llv_trend import hhv_llv_trend
from .hi_lo_trend_bars import hi_lo_trend_bars
from .high_low_poc import high_low_poc
from .historical_close_extremes import historical_close_extremes
from .historical_volatility_stochastic import historical_volatility_stochastic
from .ict_session_accumulation import ict_session_accumulation
from .inside_pin_bar import inside_pin_bar
from .jxmodi_cross import jxmodi_cross
from .last_extreme_bodies import last_extreme_bodies
from .liquidity_flow_zones import liquidity_flow_zones
from .long_wick_trial import long_wick_trial
from .lumina_trend_channel import lumina_trend_channel
from .luminous_breakout_matrix import luminous_breakout_matrix
from .luminous_volume_flow import luminous_volume_flow
from .ma_deviation_rate import ma_deviation_rate
from .mac_zlsma import mac_zlsma
from .marsi import marsi
from .matp_rsi_position import matp_rsi_position
from .midpoint_oscillation import midpoint_oscillation
from .momentum_flow_stochastic import momentum_flow_stochastic
from .multi_band_breakout import multi_band_breakout
from .normalized_momentum import normalized_momentum
from .num_day_strength_index import num_day_strength_index
from .paired_support_bands import paired_support_bands
from .pivot_crossover import pivot_crossover
from .power_bar_ratio import power_bar_ratio
from .price_exhaustion import price_exhaustion
from .price_movement_factor import price_movement_factor
from .price_oscillator_tr import price_oscillator_tr
from .price_weighted_volume_ribbon import price_weighted_volume_ribbon
from .pro_stochastics import pro_stochastics
from .profit_trailing_stop import profit_trailing_stop
from .progo import progo
from .relative_volume_breakout import relative_volume_breakout
from .return_volatility_volume import return_volatility_volume
from .saint_stochastic_alerts import saint_stochastic_alerts
from .short_cycle_rollover import short_cycle_rollover
from .smart_regression_signals import smart_regression_signals
from .squid_channel import squid_channel
from .stochastic_rmi import stochastic_rmi
from .strat_inside_sequences import strat_inside_sequences
from .strict_fractal_levels import strict_fractal_levels
from .swing_filter_ndos import swing_filter_ndos
from .taylor_high_volume_filter import taylor_high_volume_filter
from .tema_wma_retest import tema_wma_retest
from .three_four_bar_plays import three_four_bar_plays
from .tma_residual_bands import tma_residual_bands
from .top_bottom_age import top_bottom_age
from .trap_car_extremes import trap_car_extremes
from .trend_zone_averages import trend_zone_averages
from .volatility_guppy import volatility_guppy
from .volume_balance import volume_balance
from .vpa_volume import vpa_volume
from .vpe_volume_patterns import vpe_volume_patterns
from .vsa_volume_spread import vsa_volume_spread
from .webby_tightness import webby_tightness
from .webby_year_distance import webby_year_distance
from .wick_body_averages import wick_body_averages
from .year_price_extremes import year_price_extremes
from .zero_lag_lsma_turns import zero_lag_lsma_turns

__all__ = [
    "aegis_power_candles",
    "aegis_prime_flow",
    "atr_expansion_direction",
    "atr_tail_bands",
    "aura_squeeze",
    "aura_volume_delta",
    "average_proportional_capital",
    "bandwidth_expansion_state",
    "bang_for_buck",
    "bull_bear_strength",
    "buy_hold_entry_filter",
    "candle_scale_comparison",
    "cdc_rsi_divergences",
    "close_floor_position_size",
    "close_location_pressure",
    "close_trend_stochastic",
    "coefficient_variation_bands",
    "compact_range_breakout",
    "crash_finder",
    "days_drop",
    "deltalex",
    "dema_rsi",
    "dip_buyer_levels",
    "directional_candle_streaks",
    "doda_stochastic",
    "dominant_directional_atr",
    "donchian_extreme_age",
    "double_donchian_pullback",
    "dual_center_squeeze",
    "edward_dynamic_channel",
    "ema_deviation_breaks",
    "engulfing_band_trend",
    "engulfing_strength",
    "fibonacci_ghost_cloud",
    "fibonacci_wick_rejection",
    "fractal_extension_anchors",
    "full_candle_ema_cross",
    "gamma_inspired_walls",
    "gedhusek_trend_fibonacci",
    "harkat_momentum",
    "hhv_llv_trend",
    "hi_lo_trend_bars",
    "high_low_poc",
    "historical_close_extremes",
    "historical_volatility_stochastic",
    "ict_session_accumulation",
    "inside_pin_bar",
    "jxmodi_cross",
    "last_extreme_bodies",
    "liquidity_flow_zones",
    "long_wick_trial",
    "lumina_trend_channel",
    "luminous_breakout_matrix",
    "luminous_volume_flow",
    "ma_deviation_rate",
    "mac_zlsma",
    "marsi",
    "matp_rsi_position",
    "midpoint_oscillation",
    "momentum_flow_stochastic",
    "multi_band_breakout",
    "normalized_momentum",
    "num_day_strength_index",
    "paired_support_bands",
    "pivot_crossover",
    "power_bar_ratio",
    "price_exhaustion",
    "price_movement_factor",
    "price_oscillator_tr",
    "price_weighted_volume_ribbon",
    "pro_stochastics",
    "profit_trailing_stop",
    "progo",
    "relative_volume_breakout",
    "return_volatility_volume",
    "saint_stochastic_alerts",
    "short_cycle_rollover",
    "smart_regression_signals",
    "squid_channel",
    "stochastic_rmi",
    "strat_inside_sequences",
    "strict_fractal_levels",
    "swing_filter_ndos",
    "taylor_high_volume_filter",
    "tema_wma_retest",
    "three_four_bar_plays",
    "tma_residual_bands",
    "top_bottom_age",
    "trap_car_extremes",
    "trend_zone_averages",
    "volatility_guppy",
    "volume_balance",
    "vpa_volume",
    "vpe_volume_patterns",
    "vsa_volume_spread",
    "webby_tightness",
    "webby_year_distance",
    "wick_body_averages",
    "year_price_extremes",
    "zero_lag_lsma_turns",
]
