"""Review archive identity, independent numerical formulas and PineTS studies locally."""

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import road_pine_reference as oracle
from tools import validate_pine as pine
from tools import validate_tradingview as tv
from tools import validation_levels as levels

SOURCES = json.loads(
    (tv.ROOT / "projects/pine-script-indicator-expansion-009/sources.json").read_text()
)
# Calculation-only studies. Explicit recurrences distinguish Pine seeds from engine defaults.
HEADER = """//@version=6
indicator("Closed candle verification", precision=12)
safeRatio(x,y) =>
    y==0?na:x/y
age(e) =>
    float countBars = na
    countBars := e?0:countBars[1]+1
    countBars
fullHigh(x,n) =>
    peak = ta.highest(x,n)
    na(x[n-1])?na:peak
fullLow(x,n) =>
    floorValue = ta.lowest(x,n)
    na(x[n-1])?na:floorValue
firstEma(x,n) =>
    float y = na
    y := na(x) ? y[1] : na(y[1]) ? x : y[1]+(x-y[1])*2/(n+1)
    y
lastHigh(x,a,b) =>
    point = ta.pivothigh(x,a,b)
    ta.valuewhen(not na(point),point,0)
stoch9(x,h,l,n) =>
    lowValue = ta.lowest(l,math.min(bar_index+1,n))
    highValue = ta.highest(h,math.min(bar_index+1,n))
    highValue==lowValue ? na : 100*(x-lowValue)/(highValue-lowValue)
oscRange(x,n) =>
    lowValue = ta.lowest(x,math.min(bar_index+1,n))
    highValue = ta.highest(x,math.min(bar_index+1,n))
    math.round(highValue-lowValue,9)==0 ? na : 100*(x-lowValue)/(highValue-lowValue)
fullMean(x,n) =>
    missing = ta.highest(na(x)?1:0,n)
    value = ta.sma(x,n)
    missing>0?na:value
heldStrength(move,raw) =>
    float y = na
    y := move==0 and not na(y[1]) ? y[1] : raw
    y
countRun(b) =>
    float y = 0
    y := b ? nz(y[1])+1 : 0
    y
triggered(b) =>
    b and not b[1]
phase(b,s) =>
    float y = 0
    y := b?1:s?-1:nz(y[1])
    y
fullStoch(x,h,l,n) =>
    lo = fullLow(l,n)
    hi = fullHigh(h,n)
    float y = na
    y := hi==lo?y[1]:100*(x-lo)/(hi-lo)
    y
scaledMove(x,n) =>
    lo = ta.lowest(x,math.min(bar_index+1,n))
    hi = ta.highest(x,math.min(bar_index+1,n))
    na(x) ? na : hi==lo ? 0 : (x-lo)/(hi-lo)
"""
STUDIES = {
    "vpa_volume": """T0 = ta.sma(volume,{length})
V1 = T0
T2 = ta.sma(close,5)
V3 = T2
T4 = ta.linreg(V3,40,0)
T5 = close[3]
T6 = ta.linreg(T5,40,0)
V7 = ((T4-T6)/3)
T8 = ta.wma((high-close),30)
T9 = ((close-low)==0?na:(high-low)/(close-low))
T10 = ((close==low) ? T8 : T9)
T11 = math.round(T10,9)
V12 = T11
T13 = close[1]
V14 = (close>T13)
T15 = close[1]
V16 = (close<T15)
T17 = low[1]
T18 = volume[1]
T19 = volume[1]
V20 = (((((V14 and (V12<2)) and (low>T17)) or (V14 and (volume>T18))) or (V16 and (volume<T19))) and (V7>0))
T21 = volume[1]
T22 = low[1]
V23 = (((((V16 and (V12>2)) or (V16 and (volume>T21))) or ((V14 and (V12<2)) and (low<T22))) or (V14 and (V12>2))) and (V7<0))
plot(V1,"vpa_volume_baseline")
plot(V7,"vpa_volume_slope")
plot(V20 ? 1 : 0,"vpa_volume_bull")
plot(V23 ? 1 : 0,"vpa_volume_bear")
""",
    "hi_lo_trend_bars": """T0 = ta.highest(close,math.min(bar_index+1,{high_length}))
V1 = (T0-{high_shift})
T2 = ta.lowest(close,math.min(bar_index+1,{low_length}))
V3 = (T2-{low_shift})
plot(V1,"hi_lo_trend_bars_upper")
plot(V3,"hi_lo_trend_bars_lower")
""",
    "close_floor_position_size": """T0 = ta.lowest(close,math.min(bar_index+1,{length}))
V1 = T0
T2 = ((close-V1)==0?na:(({capital}*{risk_pct})/100)/(close-V1))
T3 = math.round(T2,5)
V4 = T3
plot(V1,"close_floor_position_size_floor")
plot(V4,"close_floor_position_size_units")
""",
    "pivot_crossover": """V0 = (((high+low)+close)/3)
T1 = V0[{lag_bars}]
V2 = T1
T3 = V2[{lag_bars}]
V4 = T3
T5 = ta.crossover((V0-V2),0)
V6 = T5
T7 = ta.crossover((V2-V0),0)
V8 = T7
plot(V0,"pivot_pair_pivot")
plot(V2,"pivot_pair_prior")
plot(V4,"pivot_pair_older")
plot(V6 ? 1 : 0,"pivot_crossover_rise")
plot(V8 ? 1 : 0,"pivot_crossover_fall")
""",
    "power_bar_ratio": """T0 = ta.highest(high,math.min(bar_index+1,{length}))
T1 = ta.lowest(low,math.min(bar_index+1,{length}))
T2 = (T0-T1)
T3 = T2[{lag_bars}]
V4 = T3
T5 = close[{lag_bars}]
T6 = math.abs((close-T5))
T7 = (V4==0?na:T6/V4)
V8 = T7
plot(V4,"power_bar_ratio_span")
plot(V8,"power_bar_ratio_power")
""",
    "volume_balance": """V0 = (close-open)
T1 = math.abs(V0)
V2 = ({weight}*((high-low)-T1))
T3 = math.abs(V0)
V4 = ((2*V2)+T3)
T5 = math.max(V0,0)
T6 = (V4==0?na:(V2+T5)/V4)
T7 = ((V4>0) ? (volume*T6) : 0)
V8 = T7
T9 = math.max((-V0),0)
T10 = (V4==0?na:(V2+T9)/V4)
T11 = ((V4>0) ? (volume*T10) : 0)
V12 = T11
V13 = (V8-V12)
plot(V8,"volume_balance_buy")
plot(V12,"volume_balance_sell")
plot(V13,"volume_balance_delta")
""",
    "deltalex": """T0 = close[1]
V1 = (close-T0)
T2 = math.abs(V1)
T3 = ta.highest(T2,math.min(bar_index+1,{length}))
T4 = (T3==0?na:V1/T3)
V5 = T4
T6 = close[1]
T7 = math.max(high,T6)
V8 = T7
T9 = close[1]
T10 = math.min(low,T9)
V11 = T10
T12 = ((V8-V11)==0?na:(V8-close)/(V8-V11))
V13 = T12
T14 = ((V1>0) ? (1-V13) : V13)
V15 = ((volume*V5)*T14)
plot(V5,"deltalex_strength")
plot(V15,"deltalex_delta")
""",
    "close_trend_stochastic": """T0 = stoch9(close,close,close,{length})
T1 = ta.sma(T0,{smooth})
V2 = T1
V3 = (V2>60)
V4 = (V2<40)
plot(V2,"close_trend_stochastic_score")
plot(V3 ? 1 : 0,"close_trend_stochastic_bull")
plot(V4 ? 1 : 0,"close_trend_stochastic_bear")
""",
    "crash_finder": """T0 = (low==0?na:(close-low)/low)
V1 = ({scale}*T0)
T2 = (open==0?na:(high-open)/open)
V3 = ({scale}*T2)
plot(V1,"crash_finder_bear")
plot(V3,"crash_finder_bull")
""",
    "momentum_flow_stochastic": """T0 = fullStoch(close,high,low,{length})
T1 = ta.sma(T0,{smooth})
V2 = T1
T3 = ta.sma(V2,{signal})
V4 = T3
T5 = V4[1]
V6 = (V4>=T5)
V7 = ((V4>=45) and (V4<=55))
plot(V2,"momentum_flow_stochastic_fast")
plot(V4,"momentum_flow_stochastic_slow")
plot(V6 ? 1 : 0,"momentum_flow_stochastic_rising")
plot(V7 ? 1 : 0,"momentum_flow_stochastic_neutral")
""",
    "top_bottom_age": """T0 = low[1]
T1 = ta.lowest(T0,math.min(bar_index+1,{length}))
T2 = low[{length}]
T3 = ta.lowest(T2,math.min(bar_index+1,{length}))
T4 = age(((low<T1) and (low<=T3)))
V5 = T4
T6 = high[1]
T7 = ta.highest(T6,math.min(bar_index+1,{length}))
T8 = high[{length}]
T9 = ta.highest(T8,math.min(bar_index+1,{length}))
T10 = age(((high>T7) and (high>=T9)))
V11 = T10
T12 = ta.crossover((V5-V11),0)
V13 = T12
T14 = ta.crossover((V11-V5),0)
V15 = T14
plot(V5,"top_bottom_age_bottom")
plot(V11,"top_bottom_age_top")
plot(V13 ? 1 : 0,"top_bottom_age_buy")
plot(V15 ? 1 : 0,"top_bottom_age_sell")
""",
    "fibonacci_wick_rejection": """T0 = ta.lowest(close,math.min(bar_index+1,{length}))
V1 = T0
T2 = ta.highest(close,math.min(bar_index+1,{length}))
V3 = (T2-V1)
T4 = math.max(close,open)
V5 = T4
T6 = math.min(close,open)
V7 = T6
V8 = ((((((low<=(V1+(0.236*V3))) and (V7>(V1+(0.236*V3)))) or ((low<=(V1+(0.382*V3))) and (V7>(V1+(0.382*V3))))) or ((low<=(V1+(0.5*V3))) and (V7>(V1+(0.5*V3))))) or ((low<=(V1+(0.618*V3))) and (V7>(V1+(0.618*V3))))) or ((low<=(V1+(0.764*V3))) and (V7>(V1+(0.764*V3)))))
V9 = ((((((high>=(V1+(0.236*V3))) and (V5<(V1+(0.236*V3)))) or ((high>=(V1+(0.382*V3))) and (V5<(V1+(0.382*V3))))) or ((high>=(V1+(0.5*V3))) and (V5<(V1+(0.5*V3))))) or ((high>=(V1+(0.618*V3))) and (V5<(V1+(0.618*V3))))) or ((high>=(V1+(0.764*V3))) and (V5<(V1+(0.764*V3)))))
plot(V1,"fibonacci_wick_rejection_floor")
plot(V3,"fibonacci_wick_rejection_span")
plot(V8 ? 1 : 0,"fibonacci_wick_rejection_support")
plot(V9 ? 1 : 0,"fibonacci_wick_rejection_resistance")
""",
    "smart_regression_signals": """T0 = ta.linreg(close,{length},0)
V1 = T0
T2 = ta.stdev(close,{length})
V3 = ({multiplier}*T2)
V4 = (V1+V3)
V5 = (V1-V3)
T6 = ta.crossover((close-V1),0)
V7 = T6
T8 = ta.crossover((V1-close),0)
V9 = T8
T10 = ta.crossover((high-V4),0)
V11 = T10
T12 = ta.crossover((V5-low),0)
V13 = T12
plot(V1,"smart_regression_signals_center")
plot(V4,"smart_regression_signals_upper")
plot(V5,"smart_regression_signals_lower")
plot(V7 ? 1 : 0,"smart_regression_signals_bull")
plot(V9 ? 1 : 0,"smart_regression_signals_bear")
plot(V11 ? 1 : 0,"smart_regression_signals_upper_touch")
plot(V13 ? 1 : 0,"smart_regression_signals_lower_touch")
""",
    "ma_deviation_rate": """T0 = ta.sma(close,{length})
V1 = T0
T2 = (V1==0?na:close/V1)
V3 = ((100*T2)-100)
T4 = ta.crossover((V3-{threshold}),0)
V5 = T4
T6 = ta.crossover(((-{threshold})-V3),0)
V7 = T6
plot(V3,"ma_deviation_rate_rate")
plot(V5 ? 1 : 0,"ma_deviation_rate_upper")
plot(V7 ? 1 : 0,"ma_deviation_rate_lower")
""",
    "swing_filter_ndos": """T0 = ta.highest(close,math.min(bar_index+1,{length}))
V1 = T0
T2 = ta.lowest(close,math.min(bar_index+1,{length}))
V3 = T2
T4 = close[{length}]
T5 = ((V1-V3)==0?na:(((V1-T4)+close)-V3)/(V1-V3))
V6 = (50*T5)
plot(V6,"swing_filter_ndos_score")
""",
    "trend_zone_averages": """T0 = ta.sma(close,{fast})
V1 = T0
T2 = ta.sma(close,{middle})
V3 = T2
T4 = ta.sma(close,{slow})
V5 = T4
V6 = (((V1>V3) and (V3>V5)) and (close>V1))
V7 = (((V1<V3) and (V3<V5)) and (close<V1))
T8 = triggered(V6)
V9 = T8
T10 = triggered(V7)
V11 = T10
plot(V1,"trend_zone_averages_quick")
plot(V3,"trend_zone_averages_basis")
plot(V5,"trend_zone_averages_long_ma")
plot(V6 ? 1 : 0,"trend_zone_averages_bull")
plot(V7 ? 1 : 0,"trend_zone_averages_bear")
plot(V9 ? 1 : 0,"trend_zone_averages_bull_start")
plot(V11 ? 1 : 0,"trend_zone_averages_bear_start")
""",
    "profit_trailing_stop": """T0 = ta.atr({atr_length})
V1 = T0
T2 = (((high+low)+close)/3)
T3 = T2[1]
V4 = T3
T5 = ta.highest(low,math.min(bar_index+1,{length}))
V6 = (T5-V1)
T7 = ta.lowest(high,math.min(bar_index+1,{length}))
V8 = (T7+V1)
V9 = (V4+({multiplier}*V1))
V10 = (V4-({multiplier}*V1))
T11 = ta.crossover((close-V6),0)
V12 = T11
T13 = ta.crossover((V8-close),0)
V14 = T13
T15 = ta.crossover((close-V9),0)
V16 = T15
T17 = ta.crossover((V10-close),0)
V18 = T17
plot(V6,"profit_trailing_stop_long_stop")
plot(V8,"profit_trailing_stop_short_stop")
plot(V9,"profit_trailing_stop_target")
plot(V10,"profit_trailing_stop_trail")
plot(V12 ? 1 : 0,"profit_trailing_stop_entry")
plot(V14 ? 1 : 0,"profit_trailing_stop_exit_long")
plot(V16 ? 1 : 0,"profit_trailing_stop_profit")
plot(V18 ? 1 : 0,"profit_trailing_stop_loss")
""",
    "relative_volume_breakout": """T0 = ta.sma(volume,{length})
V1 = T0
T2 = V1[1]
T3 = (T2==0?na:volume/T2)
V4 = T3
V5 = ((V4>=1.5) and (V4<{threshold}))
V6 = (V4>={threshold})
T7 = math.abs((close-open))
T8 = (open==0?na:T7/open)
V9 = (V6 and (T8>0.02))
T10 = volume[1]
V11 = ((volume>(1.8*V1)) and (T10<(1.2*V1)))
plot(V4,"relative_volume_breakout_relative")
plot(V5 ? 1 : 0,"relative_volume_breakout_mild")
plot(V6 ? 1 : 0,"relative_volume_breakout_strong")
plot(V9 ? 1 : 0,"relative_volume_breakout_confirmed")
plot(V11 ? 1 : 0,"relative_volume_breakout_spike")
""",
    "zero_lag_lsma_turns": """T0 = ta.linreg(close,{length},0)
V1 = T0
T2 = ta.linreg(V1,{length},0)
V3 = ((2*V1)-T2)
T4 = V3[1]
T5 = triggered((V3>T4))
V6 = T5
T7 = V3[1]
T8 = triggered((V3<T7))
V9 = T8
plot(V3,"zero_lag_lsma_turns_line")
plot(V6 ? 1 : 0,"zero_lag_lsma_turns_rise")
plot(V9 ? 1 : 0,"zero_lag_lsma_turns_fall")
""",
    "lumina_trend_channel": """T0 = ta.sma((close*volume),{length})
T1 = ta.sma(volume,{length})
T2 = (T1==0?na:T0/T1)
V3 = T2
T4 = ta.atr({atr_length})
V5 = ({multiplier}*T4)
V6 = (V3+V5)
V7 = (V3-V5)
T8 = ta.crossover((close-V6),0)
V9 = T8
T10 = ta.crossover((V7-close),0)
V11 = T10
plot(V3,"lumina_trend_channel_basis")
plot(V6,"lumina_trend_channel_upper")
plot(V7,"lumina_trend_channel_lower")
plot(V9 ? 1 : 0,"lumina_trend_channel_bull")
plot(V11 ? 1 : 0,"lumina_trend_channel_bear")
""",
    "dip_buyer_levels": """T0 = ta.highest(high,math.min(bar_index+1,{length}))
V1 = T0
V2 = ((V1*(100-{watch_pct}))/100)
V3 = ((V1*(100-{entry_pct}))/100)
V4 = ((V1*(100-{stop_pct}))/100)
plot(V1,"dip_buyer_levels_peak")
plot(V2,"dip_buyer_levels_watch")
plot(V3,"dip_buyer_levels_buy")
plot(V4,"dip_buyer_levels_stop")
""",
    "price_exhaustion": """T0 = firstEma(close,{fast})
T1 = firstEma(close,{slow})
V2 = (T0-T1)
T3 = stoch9(close,high,low,{length})
T4 = ta.sma(T3,{smooth})
V5 = T4
T6 = ta.atr({atr_length})
T7 = (T6==0?na:V2/T6)
V8 = (T7*V5)
plot(V2,"price_exhaustion_macd")
plot(V5,"price_exhaustion_location")
plot(V8,"price_exhaustion_score")
""",
    "double_donchian_pullback": """T0 = fullHigh(high,{inner})
V1 = T0
T2 = fullLow(low,{inner})
V3 = T2
T4 = fullHigh(high,{outer})
V5 = T4
T6 = fullLow(low,{outer})
V7 = T6
V8 = ((low==V3) and (not (low==V7)))
V9 = ((high==V1) and (not (high==V5)))
V10 = (high==V5)
V11 = (low==V7)
plot(V1,"double_donchian_pullback_top")
plot(V3,"double_donchian_pullback_bottom")
plot(V5,"double_donchian_pullback_ceiling")
plot(V7,"double_donchian_pullback_floor")
plot(V8 ? 1 : 0,"double_donchian_pullback_buy")
plot(V9 ? 1 : 0,"double_donchian_pullback_sell")
plot(V10 ? 1 : 0,"double_donchian_pullback_new_high")
plot(V11 ? 1 : 0,"double_donchian_pullback_new_low")
""",
    "bull_bear_strength": """T0 = ta.sma(close,{length})
V1 = (close-T0)
T2 = firstEma(close,{bull_length})
T3 = firstEma(close,{bear_length})
V4 = (((T2-high)+T3)-low)
T5 = ta.crossover((V1-V4),0)
V6 = T5
T7 = ta.crossover((V4-V1),0)
V8 = T7
plot(V1,"bull_bear_strength_up")
plot(V4,"bull_bear_strength_down")
plot(V6 ? 1 : 0,"bull_bear_strength_buy")
plot(V8 ? 1 : 0,"bull_bear_strength_sell")
""",
    "days_drop": """T0 = high[{lag_bars}]
T1 = (close==0?na:T0/close)
V2 = (100*(T1-1))
V3 = (V2>2.5)
V4 = (V2>4)
V5 = (V2>6)
plot(V2,"days_drop_drop")
plot(V3 ? 1 : 0,"days_drop_mild")
plot(V4 ? 1 : 0,"days_drop_medium")
plot(V5 ? 1 : 0,"days_drop_large")
""",
    "squid_channel": """V0 = ({fast}+{slow})
V1 = ({slow}+V0)
V2 = (V0+V1)
V3 = (V1+V2)
T4 = ta.wma(close,{fast})
T5 = ta.wma(T4,{slow})
T6 = ta.wma(T5,V0)
T7 = ta.wma(T6,V1)
T8 = ta.wma(T7,V2)
V9 = T8
T10 = ta.wma(V9,V3)
V11 = T10
T12 = ta.sma(V9,V3)
V13 = T12
T14 = ta.stdev(V9,V3)
V15 = ({multiplier}*T14)
V16 = (V13+V15)
V17 = (V13-V15)
T18 = V16[1]
T19 = V17[1]
T20 = triggered(((V16>T18) and (V17<T19)))
V21 = T20
plot(V11,"squid_channel_line")
plot(V16,"squid_channel_upper")
plot(V17,"squid_channel_lower")
plot(V21 ? 1 : 0,"squid_channel_expansion")
""",
    "marsi": """T0 = ta.rsi(close,{length})
V1 = T0
T2 = ta.sma(V1,{fast})
V3 = T2
T4 = ta.sma(V1,{slow})
V5 = T4
T6 = ((V3>=70) ? V3 : 70)
V7 = T6
T8 = ((V3<=30) ? V3 : 30)
V9 = T8
plot(V3,"marsi_quick")
plot(V5,"marsi_signal")
plot(V7,"marsi_above")
plot(V9,"marsi_below")
""",
    "aegis_prime_flow": """V0 = (((high+low)+close)/3)
T1 = ta.ema(V0,{length})
V2 = (V0-T1)
T3 = math.abs(V2)
T4 = ta.ema(T3,{length})
T5 = ((0.015*T4)==0?na:V2/(0.015*T4))
V6 = T5
T7 = ta.ema(V6,{smooth})
V8 = T7
T9 = ta.sma(V8,4)
V10 = T9
T11 = ta.sma(V8,10)
V12 = T11
T13 = ta.crossover((V8-V10),0)
V14 = (T13 and (V8<(-50)))
T15 = ta.crossover((V10-V8),0)
V16 = (T15 and (V8>50))
plot(V8,"aegis_prime_flow_flow")
plot(V10,"aegis_prime_flow_signal")
plot(V12,"aegis_prime_flow_money")
plot(V14 ? 1 : 0,"aegis_prime_flow_buy")
plot(V16 ? 1 : 0,"aegis_prime_flow_sell")
""",
    "compact_range_breakout": """T0 = ta.highest(close,math.min(bar_index+1,{length}))
V1 = T0
T2 = ta.lowest(close,math.min(bar_index+1,{length}))
V3 = T2
T4 = (V1==0?na:(V1-V3)/V1)
V5 = T4
T6 = volume[1]
V7 = (((close>=V1) and (V5<={compression})) and (volume>=({multiplier}*T6)))
plot(V1,"compact_range_breakout_peak")
plot(V3,"compact_range_breakout_floor")
plot(V5,"compact_range_breakout_width")
plot(V7 ? 1 : 0,"compact_range_breakout_buy")
""",
    "strat_inside_sequences": """T0 = high[{lag_bars}]
V1 = (high>T0)
T2 = low[{lag_bars}]
V3 = (low<T2)
T4 = high[{lag_bars}]
T5 = low[{lag_bars}]
V6 = ((high<T4) and (low>T5))
V7 = (V1 and V3)
T8 = low[{lag_bars}]
T9 = high[{lag_bars}]
V10 = ((V1 and (low>=T8)) or (V3 and (high<=T9)))
T11 = V7[1]
V12 = (V6 and T11)
T13 = V10[1]
V14 = (V6 and T13)
T15 = V6[1]
V16 = (V6 and T15)
plot(V6 ? 1 : 0,"strat_inside_sequences_inside")
plot(V10 ? 1 : 0,"strat_inside_sequences_directional")
plot(V7 ? 1 : 0,"strat_inside_sequences_outside")
plot(V12 ? 1 : 0,"strat_inside_sequences_three_one")
plot(V14 ? 1 : 0,"strat_inside_sequences_two_one")
plot(V16 ? 1 : 0,"strat_inside_sequences_one_one")
""",
    "engulfing_band_trend": """T0 = firstEma(close,{trend_length})
V1 = T0
T2 = ta.sma(close,{length})
V3 = T2
T4 = ta.stdev(close,{length})
V5 = ({multiplier}*T4)
V6 = (V3+V5)
V7 = (V3-V5)
T8 = (close>V1)
T9 = T8[1]
T10 = open[1]
T11 = close[1]
T12 = open[1]
V13 = ((((close>V1) or T9) and (close>=T10)) and (T11<T12))
T14 = (close<V1)
T15 = T14[1]
T16 = open[1]
T17 = close[1]
T18 = open[1]
V19 = ((((close<V1) or T15) and (close<=T16)) and (T17>T18))
plot(V1,"engulfing_band_trend_trend")
plot(V6,"engulfing_band_trend_upper")
plot(V7,"engulfing_band_trend_lower")
plot(V13 ? 1 : 0,"engulfing_band_trend_bull")
plot(V19 ? 1 : 0,"engulfing_band_trend_bear")
""",
    "num_day_strength_index": """T0 = stoch9(close,close,close,{length})
V1 = T0
T2 = ta.crossover((V1-50),0)
V3 = T2
T4 = ta.crossover((50-V1),0)
V5 = T4
plot(V1,"num_day_strength_index_strength")
plot(V3 ? 1 : 0,"num_day_strength_index_rise")
plot(V5 ? 1 : 0,"num_day_strength_index_fall")
""",
    "liquidity_flow_zones": """T0 = lastHigh(high,{depth},{depth})
V1 = T0
T2 = lastHigh((-low),{depth},{depth})
V3 = (-T2)
T4 = ta.atr({length})
V5 = (T4*{multiplier})
V6 = ((high>(V1+V5)) and (close<V1))
V7 = ((low<(V3-V5)) and (close>V3))
plot(V1,"liquidity_flow_zones_top")
plot(V3,"liquidity_flow_zones_bottom")
plot(V7 ? 1 : 0,"liquidity_flow_zones_bull")
plot(V6 ? 1 : 0,"liquidity_flow_zones_bear")
""",
    "midpoint_oscillation": """V0 = ((high+low)/2)
T1 = V0[{fast}]
T2 = (V0==0?na:(V0-T1)/V0)
V3 = (100*T2)
T4 = V0[{slow}]
T5 = (V0==0?na:(V0-T4)/V0)
V6 = (100*T5)
T7 = ta.sma(V6,5)
V8 = T7
T9 = ta.highest(V6,math.min(bar_index+1,{length}))
T10 = ta.sma(T9,10)
V11 = T10
T12 = ta.lowest(V6,math.min(bar_index+1,{length}))
T13 = ta.sma(T12,10)
V14 = T13
plot(V3,"midpoint_oscillation_quick")
plot(V6,"midpoint_oscillation_long_move")
plot(V8,"midpoint_oscillation_signal")
plot(V11,"midpoint_oscillation_upper")
plot(V14,"midpoint_oscillation_lower")
""",
    "engulfing_strength": """T0 = ta.ema(close,{length})
V1 = T0
T2 = close[1]
T3 = open[1]
T4 = close[1]
T5 = open[1]
V6 = (((((T2<T3) and (open<=T4)) and (close>T5)) and (open>V1)) and (close>V1))
T7 = close[1]
T8 = open[1]
T9 = close[1]
T10 = open[1]
V11 = (((((T7>T8) and (open>=T9)) and (close<T10)) and (open<V1)) and (close<V1))
T12 = high[1]
T13 = high[1]
T14 = close[1]
T15 = ((open==T14) ? 2 : 3)
T16 = ((close>T13) ? T15 : 0)
T17 = ((close<T12) ? 1 : T16)
T18 = (V6 ? T17 : 0)
V19 = T18
T20 = low[1]
T21 = low[1]
T22 = close[1]
T23 = ((open==T22) ? 2 : 3)
T24 = ((close<T21) ? T23 : 0)
T25 = ((close>T20) ? 1 : T24)
T26 = (V11 ? T25 : 0)
V27 = T26
V28 = (V19-V27)
plot(V1,"engulfing_strength_basis")
plot(V28,"engulfing_strength_grade")
""",
    "return_volatility_volume": """T0 = close[1]
T1 = (T0==0?na:close/T0)
V2 = (100*(T1-1))
T3 = ta.stdev(V2,{length})
V4 = ({multiplier}*T3)
T5 = ta.sma(volume,{volume_length})
T6 = (T5==0?na:volume/T5)
V7 = T6
plot(V2,"return_volatility_volume_change")
plot(V4,"return_volatility_volume_width")
plot(V7,"return_volatility_volume_relative")
""",
    "atr_expansion_direction": """T0 = firstEma(close,{length})
V1 = T0
T2 = ta.atr({atr_length})
V3 = T2
T4 = ta.sma(V3,{atr_length})
V5 = ({multiplier}*T4)
V6 = (V3>V5)
V7 = (V6 and (close>V1))
V8 = (V6 and (close<V1))
plot(V1,"atr_expansion_basis")
plot(V3,"atr_expansion_unit")
plot(V5,"atr_expansion_threshold")
plot(V7 ? 1 : 0,"atr_expansion_direction_bull")
plot(V8 ? 1 : 0,"atr_expansion_direction_bear")
""",
    "multi_band_breakout": """T0 = ta.atr({length})
V1 = ({multiplier}*T0)
T2 = ta.highest(high,math.min(bar_index+1,{length}))
T3 = firstEma((T2+V1),{length})
V4 = T3
T5 = ta.lowest(low,math.min(bar_index+1,{length}))
T6 = firstEma((T5-V1),{length})
V7 = T6
V8 = ((V4+V7)/2)
T9 = firstEma(V8,{smooth})
V10 = T9
T11 = ta.crossover((V8-V10),0)
T12 = ta.highest(V4,math.min(bar_index+1,{window}))
T13 = T12[1]
V14 = ((T11 and (V4>=T13)) and (close>V10))
T15 = ta.crossover((V10-V8),0)
T16 = ta.lowest(V7,math.min(bar_index+1,{window}))
T17 = T16[1]
V18 = ((T15 and (V7<=T17)) and (close<V10))
plot(V4,"multi_band_breakout_upper")
plot(V7,"multi_band_breakout_lower")
plot(V8,"multi_band_breakout_center")
plot(V10,"multi_band_breakout_signal")
plot(V14 ? 1 : 0,"multi_band_breakout_bull")
plot(V18 ? 1 : 0,"multi_band_breakout_bear")
""",
    "trap_car_extremes": """T0 = ta.rsi(close,{length})
V1 = T0
T2 = oscRange(V1,{window})
T3 = fullMean(T2,{smooth})
V4 = T3
T5 = fullMean(V4,{signal})
V6 = T5
T7 = math.round(V4,9)
V8 = (T7==0)
T9 = math.round(V4,9)
V10 = (T9==100)
plot(V4,"trap_car_extremes_quick")
plot(V6,"trap_car_extremes_slow")
plot(V8 ? 1 : 0,"trap_car_extremes_floor")
plot(V10 ? 1 : 0,"trap_car_extremes_ceiling")
""",
    "three_four_bar_plays": """V0 = (high-low)
T1 = ta.atr({atr_length})
T2 = math.abs((open-close))
V3 = ((V0>({multiplier}*T1)) and (T2>=(V0*0.7)))
T4 = ta.highest(high,math.min(bar_index+1,{length}))
T5 = T4[1]
V6 = (V3 and (close>T5))
T7 = ta.lowest(low,math.min(bar_index+1,{length}))
T8 = T7[1]
V9 = (V3 and (close<T8))
T10 = V0[1]
T11 = (close-(V0/2))
T12 = T11[1]
T13 = (close+(0.1*V0))
T14 = T13[1]
V15 = (((V0<(T10/2)) and (low>T12)) and (close<=T14))
T16 = V0[1]
T17 = (close+(V0/2))
T18 = T17[1]
T19 = (close-(0.1*V0))
T20 = T19[1]
V21 = (((V0<(T16/2)) and (high<T18)) and (close>=T20))
T22 = V0[2]
T23 = (close-(V0/2))
T24 = T23[2]
T25 = (close+(0.1*V0))
T26 = T25[2]
V27 = (((V0<(T22/2)) and (low>T24)) and (close<=T26))
T28 = V0[2]
T29 = (close+(V0/2))
T30 = T29[2]
T31 = (close-(0.1*V0))
T32 = T31[2]
V33 = (((V0<(T28/2)) and (high<T30)) and (close>=T32))
T34 = ta.highest(close,math.min(bar_index+1,2))
T35 = T34[1]
T36 = ta.highest(high,math.min(bar_index+1,2))
T37 = T36[1]
V38 = ((close>T35) and (high>T37))
T39 = ta.lowest(close,math.min(bar_index+1,2))
T40 = T39[1]
T41 = ta.lowest(high,math.min(bar_index+1,2))
T42 = T41[1]
V43 = ((close<T40) and (high<T42))
T44 = V6[2]
T45 = V15[1]
V46 = ((T44 and T45) and V38)
T47 = V9[2]
T48 = V21[1]
V49 = ((T47 and T48) and V43)
T50 = V6[3]
T51 = V15[2]
T52 = V27[1]
T53 = close[3]
T54 = high[3]
V55 = (((((T50 and T51) and T52) and V38) and (close>T53)) and (high>T54))
T56 = V9[3]
T57 = V21[2]
T58 = V33[1]
T59 = close[3]
T60 = high[3]
V61 = (((((T56 and T57) and T58) and V43) and (close<T59)) and (high<T60))
plot(V3 ? 1 : 0,"three_four_bar_plays_large")
plot(V46 ? 1 : 0,"three_four_bar_plays_bull_three")
plot(V49 ? 1 : 0,"three_four_bar_plays_bear_three")
plot(V55 ? 1 : 0,"three_four_bar_plays_bull_four")
plot(V61 ? 1 : 0,"three_four_bar_plays_bear_four")
""",
    "short_cycle_rollover": """T0 = ta.highest(close,math.min(bar_index+1,{length}))
V1 = T0
T2 = ta.lowest(close,math.min(bar_index+1,{length}))
V3 = T2
T4 = ta.crossover((V1-close),0)
V5 = T4
plot(V1,"short_cycle_rollover_peak")
plot(V3,"short_cycle_rollover_floor")
plot(V5 ? 1 : 0,"short_cycle_rollover_short")
""",
    "close_location_pressure": """T0 = ((high-low)==0?na:(close-low)/(high-low))
T1 = ((high!=low) ? (volume*T0) : 0)
V2 = T1
T3 = ((high-low)==0?na:(high-close)/(high-low))
T4 = ((high!=low) ? (volume*T3) : 0)
V5 = T4
T6 = ta.sma(V2,{length})
V7 = ({length}*T6)
T8 = ta.sma(V5,{length})
V9 = ({length}*T8)
V10 = (V2-V5)
plot(V7,"close_location_pressure_buyers")
plot(V9,"close_location_pressure_sellers")
plot(V10,"close_location_pressure_delta")
""",
    "edward_dynamic_channel": """T0 = fullHigh(high,{length})
V1 = T0
T2 = fullLow(low,{length})
V3 = T2
T4 = ta.ema(close,{trend_length})
V5 = T4
T6 = ta.atr({atr_length})
V7 = (T6*{multiplier})
T8 = V1[1]
V9 = ((close>(T8+V7)) and (close>V5))
T10 = V3[1]
V11 = ((close<(T10-V7)) and (close<V5))
plot(V1,"edward_dynamic_channel_upper")
plot(V3,"edward_dynamic_channel_lower")
plot(V5,"edward_dynamic_channel_trend")
plot(V9 ? 1 : 0,"edward_dynamic_channel_bull")
plot(V11 ? 1 : 0,"edward_dynamic_channel_bear")
""",
    "luminous_breakout_matrix": """T0 = ((high-low)==0?na:((close-low)-(high-close))/(high-low))
T1 = ((high==low) ? 0 : (volume*T0))
V2 = T1
T3 = ta.ema(V2,{length})
V4 = T3
T5 = ta.sma(volume,20)
T6 = ta.stdev(volume,20)
V7 = (T5+({multiplier}*T6))
V8 = (volume>V7)
plot(V2,"luminous_breakout_matrix_delta")
plot(V4,"luminous_breakout_matrix_flow")
plot(V7,"luminous_breakout_matrix_threshold")
plot(V8 ? 1 : 0,"luminous_breakout_matrix_surge")
""",
    "directional_candle_streaks": """T0 = close[1]
T1 = countRun((close>T0))
V2 = T1
T3 = close[1]
T4 = countRun((close<T3))
V5 = (-T4)
T6 = ta.sma(V2,{length})
V7 = T6
T8 = ta.sma(V5,{length})
V9 = T8
plot(V2,"directional_candle_streaks_positive_run")
plot(V5,"directional_candle_streaks_negative_run")
plot(V7,"candle_runs_up_mean")
plot(V9,"candle_runs_down_mean")
""",
    "dominant_directional_atr": """T0 = ta.tr(true)
V1 = T0
T2 = close[1]
T3 = ((close>T2) ? V1 : 0)
T4 = ta.rma(T3,{length})
V5 = T4
T6 = close[1]
T7 = ((close<T6) ? V1 : 0)
T8 = ta.rma(T7,{length})
V9 = T8
T10 = ((V9>V5) ? (-V9) : V5)
V11 = T10
T12 = ta.ema(V11,{smooth})
V13 = T12
T14 = fullHigh(V13,{window})
V15 = T14
T16 = fullLow(V13,{window})
V17 = T16
plot(V5,"datr_up")
plot(V9,"datr_down")
plot(V11,"datr_dominant")
plot(V13,"datr_signal")
plot(V15,"datr_upper")
plot(V17,"datr_lower")
""",
    "cdc_rsi_divergences": """T0 = ta.rsi(close,{length})
T1 = T0[{depth}]
V2 = T1
T3 = lastHigh(close,{depth},{depth})
V4 = T3
T5 = lastHigh((-close),{depth},{depth})
V6 = (-T5)
T7 = not na(ta.pivothigh(close,{depth},{depth}))
T8 = ta.valuewhen(T7,V2,0)
V9 = T8
T10 = not na(ta.pivothigh((-close),{depth},{depth}))
T11 = ta.valuewhen(T10,V2,0)
V12 = T11
T13 = V4[1]
V14 = (V4>T13)
T15 = V6[1]
V16 = (V6<T15)
T17 = V12[1]
T18 = V12[1]
V19 = ((V16 and (T17<30)) and (V12>T18))
T20 = V9[1]
T21 = V9[1]
V22 = ((V14 and (T20>70)) and (V9<T21))
plot(V4,"cdc_rsi_divergences_peak")
plot(V6,"cdc_rsi_divergences_floor")
plot(V14 ? 1 : 0,"cdc_rsi_divergences_higher")
plot(V16 ? 1 : 0,"cdc_rsi_divergences_lower")
plot(V19 ? 1 : 0,"cdc_rsi_divergences_bull")
plot(V22 ? 1 : 0,"cdc_rsi_divergences_bear")
""",
    "ict_session_accumulation": """T0 = close[1]
T1 = ta.cum(bar_index==0?0:(T0-open))
V2 = ({initial_shift}+T1)
T3 = ta.cum(bar_index==0?0:(close-open))
V4 = T3
plot(V2,"ict_session_accumulation_gap")
plot(V4,"ict_session_accumulation_body")
""",
    "long_wick_trial": """T0 = firstEma((high-low),{length})
T1 = ta.atr({length})
V2 = (T0-T1)
T3 = firstEma((high-low),{slow})
T4 = ta.atr({slow})
V5 = (T3-T4)
T6 = V2[{lag_bars}]
V7 = ((V2+T6)/2)
T8 = V5[{lag_bars}]
V9 = ((V5+T8)/2)
T10 = ta.atr({length})
V11 = T10
T12 = firstEma(close,21)
V13 = T12
T14 = firstEma(V13,55)
V15 = (V13-T14)
T16 = V15[5]
T17 = V15[4]
T18 = V15[3]
T19 = V15[2]
T20 = firstEma((V15-((((T16+T17)+T18)+T19)/4)),3)
V21 = T20
V22 = ((V2+V7)/2)
T23 = math.abs(V21)
V24 = (T23>(0.08*V11))
T25 = math.abs(V21)
T26 = math.abs(V22)
V27 = (((T25<(0.08*V11)) and (T26>(0.025*V11))) or (V22>(0.075*V11)))
V28 = (V22<((-0.05)*V11))
T29 = math.abs(V22)
T30 = math.abs(V21)
V31 = ((T29<(0.025*V11)) and (T30<(0.08*V11)))
plot(V2,"long_wick_trial_quick")
plot(V5,"long_wick_trial_long_term")
plot(V7,"long_wick_trial_quick_signal")
plot(V9,"long_wick_trial_slow_signal")
plot(V24 ? 1 : 0,"long_wick_trial_strong")
plot(V27 ? 1 : 0,"long_wick_trial_unusual")
plot(V28 ? 1 : 0,"long_wick_trial_down")
plot(V31 ? 1 : 0,"long_wick_trial_quiet")
""",
    "year_price_extremes": """T0 = ta.highest(high,math.min(bar_index+1,{length}))
V1 = T0
T2 = ta.lowest(low,math.min(bar_index+1,{length}))
V3 = T2
V4 = ((V1+V3)/2)
plot(V1,"year_price_extremes_peak")
plot(V3,"year_price_extremes_floor")
plot(V4,"year_price_extremes_middle")
""",
    "mac_zlsma": """T0 = ta.linreg(close,{length},0)
V1 = T0
T2 = ta.linreg(V1,{length},0)
V3 = ((2*V1)-T2)
T4 = ta.sma(V3,{smooth})
V5 = T4
T6 = ta.crossover((V3-V5),0)
V7 = T6
T8 = ta.crossover((V5-V3),0)
V9 = T8
plot(V3,"mac_zlsma_line")
plot(V5,"mac_zlsma_trigger")
plot(V7 ? 1 : 0,"mac_zlsma_bull")
plot(V9 ? 1 : 0,"mac_zlsma_bear")
""",
    "strict_fractal_levels": """T0 = high[{spacing}]
T1 = high[{spacing}]
T2 = high[(2*{spacing})]
T3 = high[(2*{spacing})]
T4 = high[(3*{spacing})]
T5 = high[(3*{spacing})]
T6 = high[(4*{spacing})]
V7 = ((((high<T0) and (T1<T2)) and (T3>T4)) and (T5>T6))
T8 = low[{spacing}]
T9 = low[{spacing}]
T10 = low[(2*{spacing})]
T11 = low[(2*{spacing})]
T12 = low[(3*{spacing})]
T13 = low[(3*{spacing})]
T14 = low[(4*{spacing})]
V15 = ((((low>T8) and (T9>T10)) and (T11<T12)) and (T13<T14))
T16 = high[(2*{spacing})]
T17 = ta.valuewhen(V7,T16,0)
V18 = T17
T19 = low[(2*{spacing})]
T20 = ta.valuewhen(V15,T19,0)
V21 = T20
V22 = ((V18+V21)/2)
plot(V18,"strict_fractal_levels_peak")
plot(V21,"strict_fractal_levels_floor")
plot(V22,"strict_fractal_levels_middle")
plot(V7 ? 1 : 0,"strict_fractal_levels_up")
plot(V15 ? 1 : 0,"strict_fractal_levels_down")
""",
    "vsa_volume_spread": """T0 = firstEma(close,{length})
T1 = firstEma(open,{length})
T2 = volume[1]
T3 = (T2==0?na:volume/T2)
V4 = ((T0-T1)*T3)
T5 = firstEma(V4,{smooth})
V6 = T5
T7 = ta.crossover(V6,0)
V8 = T7
T9 = ta.crossover((-V6),0)
V10 = T9
plot(V4,"vsa_volume_spread_spread")
plot(V6,"vsa_volume_spread_trend")
plot(V8 ? 1 : 0,"vsa_volume_spread_bull")
plot(V10 ? 1 : 0,"vsa_volume_spread_bear")
""",
    "fractal_extension_anchors": """T0 = lastHigh(high,{depth},{depth})
V1 = T0
T2 = lastHigh((-low),{depth},{depth})
V3 = (-T2)
T4 = not na(ta.pivothigh(high,{depth},{depth}))
V5 = T4
T6 = not na(ta.pivothigh((-low),{depth},{depth}))
V7 = T6
plot(V1,"fractal_extension_anchors_peak")
plot(V3,"fractal_extension_anchors_floor")
plot(V5 ? 1 : 0,"fractal_extension_anchors_upper")
plot(V7 ? 1 : 0,"fractal_extension_anchors_lower")
""",
    "historical_close_extremes": """T0 = ta.highest(close,math.min(bar_index+1,{length}))
T1 = T0[{lag_bars}]
V2 = T1
T3 = ta.lowest(close,math.min(bar_index+1,{length}))
T4 = T3[{lag_bars}]
V5 = T4
plot(V2,"historical_close_extremes_upper")
plot(V5,"historical_close_extremes_lower")
""",
    "bang_for_buck": """T0 = ta.tr(true)
T1 = ta.sma(T0,{length})
T2 = (close==0?na:({capital}*T1)/close)
V3 = (T2/100)
T4 = ta.highest(V3,math.min(bar_index+1,{window}))
V5 = T4
T6 = ta.lowest(V3,math.min(bar_index+1,{window}))
V7 = T6
plot(V3,"bang_for_buck_value")
plot(V5,"bang_for_buck_upper")
plot(V7,"bang_for_buck_lower")
""",
    "pro_stochastics": """T0 = stoch9(close,high,low,{length})
T1 = ta.sma(T0,{smooth})
V2 = T1
T3 = ta.sma(V2,{signal})
V4 = T3
V5 = ((V2>V4) and (V2<20))
V6 = ((V2<V4) and (V2>80))
plot(V2,"pro_stochastics_quick")
plot(V4,"pro_stochastics_slow")
plot(V5 ? 1 : 0,"pro_stochastics_bull")
plot(V6 ? 1 : 0,"pro_stochastics_bear")
""",
    "atr_tail_bands": """T0 = math.max(close,open)
T1 = math.min(close,open)
T2 = ta.atr({length})
T3 = (T2==0?na:((high-T0)-(T1-low))/T2)
V4 = T3
T5 = ta.sma(V4,{window})
V6 = T5
T7 = ta.stdev(V4,{window})
V8 = ({multiplier}*T7)
V9 = (V6+V8)
V10 = (V6-V8)
plot(V4,"atr_tail_bands_tail")
plot(V6,"atr_tail_bands_center")
plot(V9,"atr_tail_bands_upper")
plot(V10,"atr_tail_bands_lower")
""",
    "aura_squeeze": """T0 = ta.ema(close,{length})
V1 = T0
T2 = ta.stdev(close,{length})
V3 = ({multiplier}*T2)
T4 = ta.tr(true)
T5 = ta.ema(T4,{length})
V6 = ({factor}*T5)
V7 = (V3<V6)
T8 = V7[1]
V9 = (T8 and (not V7))
plot(V1,"aura_squeeze_basis")
plot(V3,"aura_squeeze_bb_width")
plot(V6,"aura_squeeze_kc_width")
plot(V7 ? 1 : 0,"aura_squeeze_squeeze")
plot(V9 ? 1 : 0,"aura_squeeze_release")
""",
    "dual_center_squeeze": """T0 = ta.sma(close,{length})
V1 = T0
T2 = firstEma(close,{length})
V3 = T2
T4 = ta.stdev(close,{length})
V5 = ({multiplier}*T4)
T6 = ta.tr(false)
T7 = firstEma(T6,{length})
V8 = ({factor}*T7)
V9 = (((V3+V8)-V1)-V5)
V10 = (((V1-V5)-V3)+V8)
V11 = ((V9>=0) and (V10>=0))
plot(V9,"dual_center_squeeze_upper")
plot(V10,"dual_center_squeeze_lower")
plot(V11 ? 1 : 0,"dual_center_squeeze_squeeze")
""",
    "jxmodi_cross": """T0 = ta.rsi(close,{length})
V1 = T0
T2 = ta.sma(V1,{smooth})
V3 = T2
T4 = math.round((V1-V3),9)
V5 = T4
T6 = V5[1]
V7 = ((T6<0) and (V5>0))
T8 = V5[1]
V9 = ((T8>0) and (V5<0))
plot(V1,"jxmodi_strength")
plot(V3,"jxmodi_signal")
plot(V7 ? 1 : 0,"jxmodi_cross_buy")
plot(V9 ? 1 : 0,"jxmodi_cross_sell")
""",
    "gedhusek_trend_fibonacci": """T0 = ta.highest(close,math.min(bar_index+1,{length}))
V1 = T0
T2 = ta.lowest(close,math.min(bar_index+1,{length}))
V3 = T2
V4 = (V3+(0.382*(V1-V3)))
V5 = (V3+(0.618*(V1-V3)))
T6 = ta.wma(close,{smooth})
V7 = T6
plot(V4,"gedhusek_trend_fibonacci_lower")
plot(V5,"gedhusek_trend_fibonacci_upper")
plot(V7,"gedhusek_trend_fibonacci_line")
""",
    "buy_hold_entry_filter": """T0 = firstEma(close,{length})
V1 = T0
V2 = (close-V1)
T3 = firstEma(close,{fast})
T4 = firstEma(close,{slow})
V5 = (T3-T4)
T6 = V2[1]
V7 = (((V2<={distance}) and (V2>=T6)) and (V5<=0))
plot(V1,"buy_hold_entry_filter_basis")
plot(V2,"buy_hold_entry_filter_gap")
plot(V5,"buy_hold_entry_filter_macd")
plot(V7 ? 1 : 0,"buy_hold_entry_filter_entry")
""",
    "fibonacci_ghost_cloud": """T0 = ta.highest(high,math.min(bar_index+1,{length}))
T1 = ta.highest(high,math.min(bar_index+1,5))
T2 = ta.highest(high,math.min(bar_index+1,8))
T3 = ta.highest(high,math.min(bar_index+1,13))
T4 = ta.highest(high,math.min(bar_index+1,21))
T5 = ta.highest(high,math.min(bar_index+1,34))
T6 = ta.highest(high,math.min(bar_index+1,55))
T7 = ta.highest(high,math.min(bar_index+1,89))
T8 = ta.highest(high,math.min(bar_index+1,144))
T9 = ta.highest(high,math.min(bar_index+1,233))
T10 = ta.highest(high,math.min(bar_index+1,377))
V11 = (((((((((((T0+T1)+T2)+T3)+T4)+T5)+T6)+T7)+T8)+T9)+T10)/11)
T12 = ta.lowest(high,math.min(bar_index+1,{length}))
T13 = ta.lowest(high,math.min(bar_index+1,5))
T14 = ta.lowest(high,math.min(bar_index+1,8))
T15 = ta.lowest(high,math.min(bar_index+1,13))
T16 = ta.lowest(high,math.min(bar_index+1,21))
T17 = ta.lowest(high,math.min(bar_index+1,34))
T18 = ta.lowest(high,math.min(bar_index+1,55))
T19 = ta.lowest(high,math.min(bar_index+1,89))
T20 = ta.lowest(high,math.min(bar_index+1,144))
T21 = ta.lowest(high,math.min(bar_index+1,233))
T22 = ta.lowest(high,math.min(bar_index+1,377))
V23 = (((((((((((T12+T13)+T14)+T15)+T16)+T17)+T18)+T19)+T20)+T21)+T22)/11)
plot(V11,"fibonacci_ghost_cloud_upper")
plot(V23,"fibonacci_ghost_cloud_lower")
""",
    "tema_wma_retest": """T0 = firstEma(close,{length})
V1 = T0
T2 = firstEma(V1,{length})
V3 = T2
T4 = firstEma(V3,{length})
V5 = ((3*(V1-V3))+T4)
T6 = ta.wma(close,{window})
V7 = T6
V8 = ((low<=V7) and (high>=V7))
V9 = ((V5>V7) and V8)
V10 = ((V5<V7) and V8)
plot(V5,"tema_wma_retest_tema")
plot(V7,"tema_wma_retest_line")
plot(V9 ? 1 : 0,"tema_wma_retest_buy")
plot(V10 ? 1 : 0,"tema_wma_retest_sell")
""",
    "donchian_extreme_age": """T0 = ta.highest(high,math.min(bar_index+1,{length}))
V1 = T0
T2 = ta.lowest(low,math.min(bar_index+1,{length}))
V3 = T2
V4 = ((V1+V3)/2)
T5 = age((high==V1))
V6 = T5
T7 = age((low==V3))
V8 = T7
T9 = ((V8>V6) ? 1 : 0)
T10 = ((V6>V8) ? 2 : T9)
V11 = T10
T12 = ta.crossover((close-V4),0)
V13 = T12
T14 = ta.crossover((V4-close),0)
V15 = T14
plot(V4,"donchian_extreme_age_middle")
plot(V6,"donchian_extreme_age_since_high")
plot(V8,"donchian_extreme_age_since_low")
plot(V11,"donchian_extreme_age_direction")
plot(V13 ? 1 : 0,"donchian_extreme_age_bull")
plot(V15 ? 1 : 0,"donchian_extreme_age_bear")
""",
    "aura_volume_delta": """T0 = ((close<open) ? (-volume) : 0)
T1 = ((close>open) ? volume : T0)
V2 = T1
T3 = ta.ema(V2,{length})
V4 = T3
T5 = ta.ema(V4,{smooth})
V6 = T5
T7 = ta.crossover((V4-V6),0)
V8 = (T7 and (V4>0))
T9 = ta.crossover((V6-V4),0)
V10 = (T9 and (V4<0))
plot(V4,"aura_volume_delta_flow")
plot(V6,"aura_volume_delta_signal")
plot(V8 ? 1 : 0,"aura_volume_delta_buy")
plot(V10 ? 1 : 0,"aura_volume_delta_sell")
""",
    "full_candle_ema_cross": """T0 = firstEma(close,{length})
V1 = T0
T2 = triggered((high<V1))
V3 = T2
T4 = triggered((low>V1))
V5 = T4
plot(V1,"full_ema_basis")
plot(V3 ? 1 : 0,"full_candle_ema_cross_entry")
plot(V5 ? 1 : 0,"full_candle_ema_cross_exit_short")
""",
    "luminous_volume_flow": """T0 = math.round(((close-low)-(high-close)),9)
T1 = (((T0>0) or (close>open)) ? volume : 0)
V2 = T1
T3 = math.round(((close-low)-(high-close)),9)
T4 = (((T3<0) or (close<open)) ? volume : 0)
V5 = T4
T6 = ta.ema((V2-V5),{length})
V7 = T6
T8 = ta.sma(V7,{smooth})
V9 = T8
T10 = ta.crossover((V7-V9),0)
V11 = (T10 and (V7<0))
T12 = ta.crossover((V9-V7),0)
V13 = (T12 and (V7>0))
plot(V7,"luminous_volume_flow_flow")
plot(V9,"luminous_volume_flow_signal")
plot(V11 ? 1 : 0,"luminous_volume_flow_buy")
plot(V13 ? 1 : 0,"luminous_volume_flow_sell")
""",
    "progo": """T0 = ta.sma((close-open),{smooth})
V1 = T0
T2 = close[1]
T3 = (T2==0?na:open/T2)
T4 = ta.sma(T3,{length})
V5 = T4
plot(V1,"progo_intrabar")
plot(V5,"progo_gap")
""",
    "gamma_inspired_walls": """T0 = ta.ema(close,{length})
V1 = T0
T2 = ta.atr({atr_length})
V3 = ({multiplier}*T2)
V4 = (V1+V3)
V5 = (V1-V3)
V6 = ((close>=V5) and (close<=V4))
T7 = triggered(V6)
V8 = T7
plot(V1,"gamma_inspired_walls_center")
plot(V4,"gamma_inspired_walls_upper")
plot(V5,"gamma_inspired_walls_lower")
plot(V8 ? 1 : 0,"gamma_inspired_walls_entry")
""",
    "paired_support_bands": """T0 = firstEma(close,{fast})
V1 = T0
T2 = ta.sma(close,10)
V3 = T2
T4 = firstEma(close,{slow})
V5 = T4
T6 = ta.sma(close,30)
V7 = T6
plot(V1,"paired_support_bands_quick")
plot(V3,"paired_support_bands_quick_mean")
plot(V5,"paired_support_bands_medium")
plot(V7,"paired_support_bands_medium_mean")
""",
    "matp_rsi_position": """T0 = ta.rsi(close,{length})
V1 = T0
T2 = ((V1>50) ? 0.98 : 1.02)
V3 = (((open+close)/2)*T2)
T4 = firstEma(close,{fast})
V5 = T4
T6 = firstEma(close,{slow})
V7 = T6
plot(V3,"matp_rsi_position_position")
plot(V5,"matp_rsi_position_quick")
plot(V7,"matp_rsi_position_signal")
""",
    "tma_residual_bands": """V0 = (((high+low)+close)/3)
T1 = ta.sma(V0,{length})
T2 = ta.sma(T1,{length})
V3 = T2
V4 = (V0-V3)
T5 = firstEma((V4*V4),((4*{length})+1))
T6 = math.sqrt(T5)
V7 = ({multiplier}*T6)
V8 = (V3+V7)
V9 = (V3-V7)
plot(V3,"tma_residual_bands_center")
plot(V8,"tma_residual_bands_upper")
plot(V9,"tma_residual_bands_lower")
""",
    "last_extreme_bodies": """T0 = fullHigh(high,{length})
V1 = T0
T2 = fullHigh(open,{length})
T3 = fullHigh(close,{length})
T4 = math.max(T2,T3)
V5 = T4
T6 = fullLow(low,{length})
V7 = T6
T8 = fullLow(open,{length})
T9 = fullLow(close,{length})
T10 = math.min(T8,T9)
V11 = T10
plot(V1,"last_extreme_bodies_peak")
plot(V5,"last_extreme_bodies_body_high")
plot(V7,"last_extreme_bodies_floor")
plot(V11,"last_extreme_bodies_body_low")
""",
    "inside_pin_bar": """T0 = ta.highest(high,math.min(bar_index+1,{length}))
T1 = T0[1]
T2 = ta.lowest(low,math.min(bar_index+1,{length}))
T3 = T2[1]
V4 = ((high<T1) and (low>T3))
T5 = math.abs((close-open))
V6 = T5
T7 = math.max(close,open)
T8 = math.min(close,open)
T9 = math.max((high-T7),(T8-low))
V10 = T9
V11 = ((V10>(V6*{multiplier})) and (V6<(0.3*(high-low))))
V12 = (V4 and V11)
plot(V4 ? 1 : 0,"inside_pin_bar_inside")
plot(V11 ? 1 : 0,"inside_pin_bar_pin")
plot(V12 ? 1 : 0,"inside_pin_bar_both")
""",
    "webby_year_distance": """T0 = ta.highest(high,math.min(bar_index+1,{length}))
V1 = T0
T2 = (V1==0?na:(close-V1)/V1)
V3 = (100*T2)
T4 = math.max(V3,(-{floor_pct}))
V5 = T4
plot(V1,"webby_year_distance_peak")
plot(V3,"webby_year_distance_distance")
plot(V5,"webby_year_distance_display")
""",
    "vpe_volume_patterns": """V0 = (high-low)
T1 = math.abs((close-open))
V2 = T1
T3 = math.max(close,open)
V4 = (high-T3)
T5 = math.min(close,open)
V6 = (T5-low)
T7 = volume[1]
V8 = (volume>T7)
V9 = ((V8 and (V0>0)) and (V2<=(V0*0.1)))
V10 = ((V8 and (V2>0)) and (V2>=(0.1*V0)))
T11 = math.max(close,open)
V12 = (((V10 and (V6>=({multiplier}*V2))) and (V4<V2)) and (T11>(high-(0.33*V0))))
T13 = math.min(close,open)
V14 = (((V10 and (V4>=({multiplier}*V2))) and (V6<V2)) and (T13<(low+(0.33*V0))))
plot(V8 ? 1 : 0,"vpe_volume_patterns_active")
plot(V9 ? 1 : 0,"vpe_volume_patterns_doji")
plot(V12 ? 1 : 0,"vpe_volume_patterns_hammer")
plot(V14 ? 1 : 0,"vpe_volume_patterns_star")
""",
    "volatility_guppy": """T0 = firstEma((high-low),{length})
T1 = (T0==0?na:close/T0)
V2 = T1
T3 = firstEma(V2,21)
V4 = T3
T5 = firstEma(V2,24)
V6 = T5
T7 = firstEma(V2,200)
V8 = T7
plot(V2,"volatility_guppy_unit")
plot(V4,"volatility_guppy_quick")
plot(V6,"volatility_guppy_slow")
plot(V8,"volatility_guppy_baseline")
""",
    "dema_rsi": """T0 = firstEma(close,{length})
T1 = firstEma(T0,{length})
V2 = T1
T3 = ta.rsi(V2,{window})
V4 = T3
T5 = firstEma(V4,{smooth})
V6 = T5
plot(V2,"dema_rsi_line")
plot(V4,"dema_rsi_strength")
plot(V6,"dema_rsi_signal")
""",
    "harkat_momentum": """V0 = ((high+low)/2)
V1 = (high-low)
T2 = firstEma(V1,{length})
T3 = V0[1]
T4 = V0[{length}]
T5 = (((T3+T4)/2)==0?na:T2/((T3+T4)/2))
V6 = (100*T5)
T7 = V1[1]
T8 = V0[1]
T9 = (T8==0?na:T7/T8)
V10 = (100*T9)
V11 = ((V6+V10)/2)
plot(V6,"harkat_momentum_slow")
plot(V10,"harkat_momentum_quick")
plot(V11,"harkat_momentum_score")
""",
    "aegis_power_candles": """T0 = ta.ema(close,{length})
V1 = T0
T2 = ta.atr({length})
V3 = ({multiplier}*T2)
V4 = (V1+V3)
V5 = (V1-V3)
T6 = ta.ema(close,{smooth})
V7 = T6
V8 = ((close>V7) and (close>=open))
V9 = ((close<V7) and (close<=open))
T10 = ta.crossover((close-V4),0)
V11 = (T10 and (close>V7))
T12 = ta.crossover((V5-close),0)
V13 = (T12 and (close<V7))
plot(V4,"aegis_power_candles_upper")
plot(V5,"aegis_power_candles_lower")
plot(V7,"aegis_power_candles_trend")
plot(V8 ? 1 : 0,"aegis_power_candles_bull")
plot(V9 ? 1 : 0,"aegis_power_candles_bear")
plot(V11 ? 1 : 0,"aegis_power_candles_buy")
plot(V13 ? 1 : 0,"aegis_power_candles_sell")
""",
    "doda_stochastic": """T0 = firstEma(close,{length})
V1 = T0
T2 = ta.lowest(V1,math.min(bar_index+1,{window}))
V3 = T2
T4 = ta.highest(V1,math.min(bar_index+1,{window}))
V5 = (T4-V3)
T6 = (V5==0?na:(V1-V3)/V5)
T7 = ((V5==0) ? 0 : (100*T6))
V8 = T7
T9 = firstEma(V8,{length})
V10 = T9
T11 = firstEma(V10,{smooth})
V12 = T11
plot(V10,"doda_stochastic_line")
plot(V12,"doda_stochastic_signal")
""",
    "price_movement_factor": """T0 = close[{lag_bars}]
T1 = (T0==0?na:close/T0)
V2 = T1
T3 = firstEma(V2,{length})
T4 = firstEma(T3,{length})
T5 = ta.hma(T4,{window})
V6 = T5
T7 = V6[1]
T8 = ta.sma(T7,{smooth})
V9 = T8
V10 = (V6>V9)
plot(V6,"price_movement_factor_line")
plot(V9,"price_movement_factor_signal")
plot(V10 ? 1 : 0,"price_movement_factor_bull")
""",
    "high_low_poc": """T0 = ta.highest(high,math.min(bar_index+1,{length}))
T1 = ta.lowest(low,math.min(bar_index+1,{length}))
V2 = ((T0+T1)/2)
T3 = ta.sma(close,{smooth})
V4 = T3
V5 = (V2-V4)
plot(V2,"high_low_poc_middle")
plot(V4,"high_low_poc_baseline")
plot(V5,"high_low_poc_gap")
""",
    "saint_stochastic_alerts": """T0 = stoch9(close,high,low,{length})
T1 = ta.sma(T0,{smooth})
V2 = T1
T3 = ta.sma(V2,{signal})
V4 = T3
T5 = ta.crossover((V2-80),0)
V6 = T5
T7 = ta.crossover((20-V2),0)
V8 = T7
T9 = ta.crossover((V2-V4),0)
T10 = ta.crossover((V4-V2),0)
V11 = (T9 or T10)
plot(V2,"saint_stochastic_alerts_quick")
plot(V4,"saint_stochastic_alerts_slow")
plot(V6 ? 1 : 0,"saint_stochastic_alerts_overbought")
plot(V8 ? 1 : 0,"saint_stochastic_alerts_oversold")
plot(V11 ? 1 : 0,"saint_stochastic_alerts_change")
""",
    "bandwidth_expansion_state": """T0 = ta.stdev(close,{length})
T1 = ta.sma(close,{length})
T2 = (T1==0?na:T0/T1)
V3 = ((200*{multiplier})*T2)
T4 = V3[1]
T5 = math.round((V3-T4),9)
V6 = T5
T7 = fullHigh(V3,{window})
V8 = T7
T9 = fullLow(V3,{window})
V10 = T9
V11 = (V6>={threshold})
V12 = (V6<0)
plot(V3,"bandwidth_expansion_state_width")
plot(V6,"bandwidth_expansion_state_delta")
plot(V8,"bandwidth_expansion_state_peak")
plot(V10,"bandwidth_expansion_state_floor")
plot(V11 ? 1 : 0,"bandwidth_expansion_state_expansion")
plot(V12 ? 1 : 0,"bandwidth_expansion_state_contraction")
""",
    "average_proportional_capital": """V0 = (close*volume)
T1 = ta.highest(V0,math.min(bar_index+1,{length}))
T2 = (T1==0?na:V0/T1)
V3 = (80*T2)
T4 = firstEma(V3,{length})
V5 = (V3-T4)
T6 = ta.sma(V5,5)
V7 = T6
T8 = ta.sma(V5,20)
V9 = T8
plot(V3,"average_proportional_capital_level")
plot(V5,"average_proportional_capital_flow")
plot(V7,"average_proportional_capital_quick")
plot(V9,"average_proportional_capital_slow")
""",
    "taylor_high_volume_filter": """T0 = ta.rma(volume,{length})
V1 = T0
T2 = (V1==0?na:volume/V1)
V3 = (100*T2)
T4 = ((V3<{threshold}) ? 0 : volume)
V5 = T4
plot(V1,"taylor_high_volume_filter_average")
plot(V3,"taylor_high_volume_filter_relative")
plot(V5,"taylor_high_volume_filter_filtered")
""",
    "webby_tightness": """T0 = ta.atr(3)
T1 = ta.atr(5)
T2 = ta.atr(8)
V3 = (((T0+T1)+T2)/3)
T4 = ta.atr(55)
T5 = ta.atr(89)
T6 = ta.atr(144)
V7 = (((T4+T5)+T6)/3)
T8 = math.max(V7,V3)
T9 = (T8==0?na:(V7-V3)/T8)
V10 = T9
T11 = firstEma(V10,{smooth})
V12 = T11
T13 = ta.highest(V10,math.min(bar_index+1,{window}))
V14 = T13
T15 = ta.lowest(V10,math.min(bar_index+1,{window}))
V16 = T15
plot(V10,"webby_tightness_score")
plot(V12,"webby_tightness_signal")
plot(V14,"webby_tightness_peak")
plot(V16,"webby_tightness_floor")
""",
    "wick_body_averages": """T0 = math.abs((open-close))
V1 = T0
T2 = math.abs(((high-low)-V1))
V3 = T2
T4 = firstEma(V1,{length})
V5 = T4
T6 = firstEma(V3,{length})
V7 = T6
plot(V5,"wick_body_averages_body_mean")
plot(V7,"wick_body_averages_wick_mean")
""",
    "price_weighted_volume_ribbon": """V0 = (close*volume)
T1 = firstEma(V0,{fast})
V2 = T1
T3 = firstEma(V0,{medium})
V4 = T3
T5 = firstEma(V0,{slow})
V6 = T5
T7 = firstEma(V0,{reference})
V8 = T7
plot(V0,"price_weighted_volume_ribbon_value")
plot(V2,"price_weighted_volume_ribbon_quick")
plot(V4,"price_weighted_volume_ribbon_middle")
plot(V6,"price_weighted_volume_ribbon_long_term")
plot(V8,"price_weighted_volume_ribbon_baseline")
""",
    "hhv_llv_trend": """T0 = ta.highest(high,math.min(bar_index+1,{fast}))
V1 = T0
T2 = ta.lowest(low,math.min(bar_index+1,{fast}))
V3 = T2
T4 = ta.highest(high,math.min(bar_index+1,{slow}))
V5 = T4
T6 = ta.lowest(low,math.min(bar_index+1,{slow}))
V7 = T6
V8 = (V1==V5)
V9 = (V3==V7)
plot(V1,"hhv_llv_trend_upper")
plot(V3,"hhv_llv_trend_lower")
plot(V5,"hhv_llv_trend_ceiling")
plot(V7,"hhv_llv_trend_floor")
plot(V8 ? 1 : 0,"hhv_llv_trend_recent_high")
plot(V9 ? 1 : 0,"hhv_llv_trend_recent_low")
""",
    "ema_deviation_breaks": """T0 = ta.ema(close,{length})
V1 = T0
T2 = ta.stdev(V1,{window})
V3 = T2
V4 = (V1+(V3*{upper_mult}))
V5 = (V1-(V3*{lower_mult}))
T6 = phase((close>V4),(close<V5))
V7 = T6
T8 = triggered((V7==1))
V9 = T8
T10 = triggered((V7==(-1)))
V11 = T10
plot(V1,"ema_deviation_breaks_line")
plot(V4,"ema_deviation_breaks_upper")
plot(V5,"ema_deviation_breaks_lower")
plot(V7,"ema_deviation_breaks_direction")
plot(V9 ? 1 : 0,"ema_deviation_breaks_buy")
plot(V11 ? 1 : 0,"ema_deviation_breaks_sell")
""",
    "coefficient_variation_bands": """T0 = ta.sma(close,{length})
V1 = T0
T2 = ta.stdev(close,{window})
T3 = (V1==0?na:T2/V1)
V4 = T3
V5 = (V1+((V1*V4)*{upper_mult}))
V6 = (V1-((V1*V4)*{lower_mult}))
T7 = phase((close>V5),(close<V6))
V8 = T7
plot(V1,"coefficient_variation_bands_center")
plot(V4,"coefficient_variation_bands_coefficient")
plot(V5,"coefficient_variation_bands_upper")
plot(V6,"coefficient_variation_bands_lower")
plot(V8,"coefficient_variation_bands_direction")
""",
    "stochastic_rmi": """T0 = close[{lag_bars}]
V1 = (close-T0)
T2 = math.max(V1,0)
T3 = ta.rma(T2,{length})
V4 = T3
T5 = math.max((-V1),0)
T6 = ta.rma(T5,{length})
V7 = T6
T8 = ((V4+V7)==0?na:V4/(V4+V7))
T9 = ((V7==0) ? 100 : (100*T8))
V10 = heldStrength(V1,T9)
T11 = oscRange(V10,{window})
T12 = fullMean(T11,{smooth})
V13 = T12
T14 = fullMean(V13,{signal})
V15 = T14
plot(V10,"stochastic_rmi_strength")
plot(V13,"stochastic_rmi_quick")
plot(V15,"stochastic_rmi_slow")
""",
    "price_oscillator_tr": """T0 = stoch9(close,high,low,{length})
V1 = ((2*T0)-100)
T2 = firstEma(V1,{smooth})
V3 = T2
T4 = ta.crossover((V1-V3),0)
V5 = T4
T6 = ta.crossover((V3-V1),0)
V7 = T6
plot(V1,"price_oscillator_tr_line")
plot(V3,"price_oscillator_tr_signal")
plot(V5 ? 1 : 0,"price_oscillator_tr_bull")
plot(V7 ? 1 : 0,"price_oscillator_tr_bear")
""",
    "historical_volatility_stochastic": """T0 = stoch9(close,high,low,{length})
V1 = T0
T2 = ta.sma(V1,{fast})
V3 = T2
T4 = ta.sma(V1,{slow})
V5 = T4
T6 = ta.stdev(close,{window})
T7 = firstEma(T6,{window})
V8 = (100*T7)
T9 = stoch9(V8,V8,V8,{window})
V10 = T9
T11 = not na(V10)
T12 = (T11 ? V10 : 0)
V13 = T12
plot(V3,"historical_volatility_stochastic_quick")
plot(V5,"historical_volatility_stochastic_signal")
plot(V13,"historical_volatility_stochastic_volatility")
""",
    "candle_scale_comparison": """T0 = math.max((close-open),0)
T1 = ta.sma(T0,{length})
V2 = T1
T3 = math.max((open-close),0)
T4 = ta.sma(T3,{length})
V5 = T4
T6 = math.round((V2-V5),9)
V7 = (T6>0)
T8 = math.round((V2-V5),9)
V9 = (T8<0)
plot(V2,"candle_scale_comparison_buyers")
plot(V5,"candle_scale_comparison_sellers")
plot(V7 ? 1 : 0,"candle_scale_comparison_bull")
plot(V9 ? 1 : 0,"candle_scale_comparison_bear")
""",
    "normalized_momentum": """T0 = close[{fast}]
V1 = (close-T0)
T2 = close[{slow}]
V3 = (close-T2)
T4 = scaledMove(V1,{fast})
V5 = T4
T6 = scaledMove(V3,{slow})
V7 = T6
plot(V5,"normalized_momentum_quick")
plot(V7,"normalized_momentum_signal")
""",
}


def study(name, params):
    return HEADER + STUDIES[name].format(**{**oracle.CASES[name]["defaults"], **params})


def validate(name, bars, runtime, root):
    case = oracle.CASES[name]
    src = {
        "archive_sha256": SOURCES[name]["sha256"],
        "runner": tv.sha(pine.PROJECT / "pinets.cjs"),
        "version": pine.VERSIONS["pinets"],
        "oracle": tv.sha(Path(oracle.__file__)),
    }
    passed = True
    for alt in (False, True):
        key = name + ("_alt" if alt else "")
        params = case["alternate"] if alt else {}
        spec = {
            "id": key,
            "name": name,
            "params": params,
            "outputs": {col: col for col in case["outputs"]},
            "signals": case["signals"],
            "new_indicator": True,
            "decimals": 12,
        }
        code = study(name, params)

        def form(data, alt=alt):
            return oracle.reference(data, name, alt)

        def run(data, code=code):
            return pine.execute(data, "pinets", runtime, case["outputs"], code)

        a = pine.run_case(
            root / key / "formula",
            bars,
            spec,
            dict(src, provider="Independent formula"),
            form,
            "mathematical",
        )
        b = pine.run_case(
            root / key / "engine",
            bars,
            spec,
            dict(src, provider="PineTS", sha256=hashlib.sha256(code.encode()).hexdigest()),
            run,
            "external",
        )
        verdict = levels.assess([a, b])
        print(key, verdict["level"], verdict["status"], flush=True)
        passed &= verdict["level"] == "V3" and verdict["status"] == "PASS"
    return passed


def main():
    from concurrent.futures import ThreadPoolExecutor

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--pinets", type=Path, default=tv.ROOT / ".pine-env/node_modules/pinets")
    parser.add_argument(
        "--output", type=Path, help="Fresh directory outside the checkout for evidence"
    )
    args = parser.parse_args()
    if set(STUDIES) != set(SOURCES) or set(SOURCES) != set(oracle.CASES):
        parser.error("Incomplete study coverage")
    for source in SOURCES.values():
        pine.archived(args.archive, source)
    bars = oracle.market()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        if args.output:
            root = args.output.resolve()
            if root.is_relative_to(tv.ROOT):
                parser.error("Keep review files outside the checkout")
            root.mkdir(parents=True)
        with ThreadPoolExecutor(4) as pool:
            results = list(
                pool.map(lambda name: validate(name, bars, args.pinets.resolve(), root), STUDIES)
            )
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
