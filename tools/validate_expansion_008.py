"""Review archive identity, independent numerical formulas and PineTS studies locally."""

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import expansion_008_reference as oracle
from tools import validate_pine as pine
from tools import validate_tradingview as tv
from tools import validation_levels as levels

SOURCES = json.loads(
    (tv.ROOT / "projects/pine-script-indicator-expansion-008/sources.json").read_text()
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
linearQuartile(x,n,q) =>
    pos = math.max(0,math.min(n-1,n*q/100-0.5))
    lower = ta.percentile_nearest_rank(x,n,100*(math.floor(pos)+0.5)/n)
    upper = ta.percentile_nearest_rank(x,n,100*(math.ceil(pos)+0.5)/n)
    lower+(upper-lower)*(pos-math.floor(pos))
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
stable(x,n) =>
    lo = ta.lowest(x,math.min(bar_index+1,n))
    hi = ta.highest(x,math.min(bar_index+1,n))
    hi-lo<=0.0001?na:100*(x-lo)/(hi-lo)
scaled(x,n) =>
    lo = ta.lowest(x,math.min(bar_index+1,n))
    hi = ta.highest(x,math.min(bar_index+1,n))
    hi==lo?na:x>=hi?100:x<=lo?0:100*(x-lo)/(hi-lo)
lastHigh(x,a,b) =>
    point = ta.pivothigh(x,a,b)
    ta.valuewhen(not na(point),point,0)
ratchet(price,boundary) =>
    float y = na
    y := price[1]>y[1]?math.max(boundary,y[1]):boundary
    y
pole(x,f) =>
    float y = na
    y := nz(x[1])+f*(nz(y[1])-x)
    y
turn(x,n) =>
    x[4*n]<x[3*n] and x[3*n]<x[2*n] and x[2*n]>x[n] and x[n]>x
twoPole(x) =>
    a = 1.414*math.pi/3
    d = math.exp(-a)
    b = 2*d*math.cos(a)
    float y = na
    y := na(y[2])?x:(1-b+d*d)*(x+x[1])/2+b*y[1]-d*d*y[2]
    y
"""
STUDIES = {
    "faith_indicator": """T0 = ta.highest(volume,math.min(bar_index+1,30))
V0 = (200*(T0==0?na:volume/T0))
T2 = high[1]
T3 = volume[1]
T4 = (((high>T2) and (volume>T3)) ? V0 : 0)
V1 = T4
T6 = low[1]
T7 = volume[1]
T8 = (((low<T6) and (volume>T7)) ? V0 : 0)
V2 = T8
T10 = ta.sma((V1-V2),{length})
V3 = T10
T12 = math.abs(V3)
V4 = T12
T14 = ((V4>0) ? 1 : 0)
T15 = ((V4>10) ? 2 : T14)
T16 = ((V4>20) ? 4 : T15)
T17 = ((V4>40) ? 6 : T16)
T18 = ((V4>60) ? 8 : T17)
V5 = T18
T20 = ((V3<0) ? (-V5) : V5)
V6 = T20
plot(V3,"faith_spread")
plot(V6,"faith_score")
""",
    "amazing_oscillator": """V0 = ((high+low)/2)
T1 = ta.sma(V0,5)
T2 = ta.sma(V0,34)
V1 = (T1-T2)
T4 = ta.rsi(V1,{length})
V2 = (T4-50)
T6 = ta.crossover((V2+30),0)
V3 = T6
T8 = ta.crossunder((V2-30),0)
V4 = T8
plot(V2,"amaz_value")
plot(V3 ? 1 : 0,"amaz_bull")
plot(V4 ? 1 : 0,"amaz_bear")
""",
    "max_gain_loss": """T0 = ta.lowest(low,math.min(bar_index+1,{length}))
V0 = T0
T2 = ta.highest(high,math.min(bar_index+1,{length}))
V1 = T2
V2 = (100*(V0==0?na:(high-V0)/V0))
V3 = (100*(V1==0?na:(V1-low)/V1))
V4 = (100*((100+V2)==0?na:V2/(100+V2)))
V5 = (100*((100-V3)==0?na:V3/(100-V3)))
plot(V2,"mgl_gain")
plot(V3,"mgl_loss")
plot(V4,"mgl_adjusted_gain")
plot(V5,"mgl_adjusted_loss")
""",
    "displacement_gap": """T0 = math.abs((close-open))
V0 = T0
T2 = ta.stdev(V0,{length})
V1 = (T2*{strength})
T4 = close[1]
T5 = open[1]
T6 = high[2]
T7 = low[2]
T8 = ((T4>T5) ? (low>T6) : (high<T7))
V2 = T8
T10 = V0[1]
T11 = V1[1]
V3 = ((T10>T11) and V2)
plot(V1,"dgap_threshold")
plot(V3 ? 1 : 0,"dgap_event")
""",
    "liquidity_sweeps": """T0 = lastHigh(high,{left},{right})
V0 = T0
T2 = lastHigh((-low),{left},{right})
V1 = (-T2)
V2 = ((low<V1) and (close>V1))
V3 = ((high>V0) and (close<V0))
plot(V0,"sweep_peak")
plot(V1,"sweep_floor")
plot(V2 ? 1 : 0,"sweep_bull")
plot(V3 ? 1 : 0,"sweep_bear")
""",
    "liquidity_rejection_targets": """resistance = lastHigh(high,{depth},{depth})
support = -lastHigh(-low,{depth},{depth})
plot(low<support and close>support?1:0,"lrt_buy")
plot(high>resistance and close<resistance?1:0,"lrt_sell")
plot(close-low,"lrt_long_risk")
plot(high-close,"lrt_short_risk")
plot(close+{reward}*(close-low),"lrt_long_target")
plot(close-{reward}*(high-close),"lrt_short_target")
""",
    "accelerator_oscillator_plus": """fast = firstEma(close,{fast})-firstEma(close,{slow})
slow = ta.sma(close,{fast})-ta.sma(close,{slow})
plot(fast-firstEma(fast,{signal}),"acop_ema_ema")
plot(fast-ta.sma(fast,{signal}),"acop_ema_sma")
plot(slow-firstEma(slow,{signal}),"acop_sma_ema")
plot(slow-ta.sma(slow,{signal}),"acop_sma_sma")
""",
    "raschke_compass": """rate = ta.roc(close,{length})
projection = close[1]+(close-close[{length}])
plot(rate,"rcmp_rate")
plot(projection,"rcmp_comparison")
plot(rate>rate[1] and close>projection?1:0,"rcmp_bull")
plot(rate<rate[1] and close<projection?1:0,"rcmp_bear")
""",
    "atr_probability_index": """period = math.max(8,{length})
distance = 8.5*ta.atr(period)
center = ta.sma(hl2,period)
float sumSquares = 0.0
for i=0 to period-1
    sumSquares += math.pow(high[i]-center,2)+math.pow(low[i]-center,2)
scale = math.sqrt(sumSquares/(2*period))
z = distance/({length}*scale*math.sqrt(2))
residual(x) =>
    math.pow(1+0.278393*x+0.230389*x*x+0.000972*math.pow(x,3)+0.078108*math.pow(x,4),-4)
plot(close+distance,"atpi_upper")
plot(close-distance,"atpi_lower")
plot(50*(residual(z)+residual(100/math.sqrt(2))),"atpi_score")
""",
    "hull_candle_strength": """power = ta.hma(100*(close-open)/(high-low),{length})
mid = ta.sma(power,{length})
width = ta.stdev(power,{length})*2
plot(power,"hcs_value")
plot(mid,"hcs_center")
plot(mid+width,"hcs_upper")
plot(mid-width,"hcs_lower")
plot(ta.crossover(power,mid)?1:0,"hcs_bull")
plot(ta.crossunder(power,mid)?1:0,"hcs_bear")
""",
    "short_term_reversals": """V0 = (((high-low)*{zone})/100)
T1 = high[1]
T2 = low[1]
V1 = ((high<T1) and (low<T2))
T4 = high[1]
T5 = low[1]
V2 = ((high>T4) and (low>T5))
T7 = close[1]
V3 = (((V1 and (open<(low+V0))) and (close>(high-V0))) and (close>T7))
T9 = close[1]
V4 = (((V2 and (open>(high-V0))) and (close<(low+V0))) and (close<T9))
plot(V3 ? 1 : 0,"strv_bull")
plot(V4 ? 1 : 0,"strv_bear")
""",
    "triangle_breakout": """T0 = close[1]
V0 = T0
T2 = ta.highest(V0,math.min(bar_index+1,40))
T3 = ta.lowest(V0,math.min(bar_index+1,40))
V1 = (T2<(1.1*T3))
T5 = ta.highest(V0,math.min(bar_index+1,20))
T6 = ta.lowest(V0,math.min(bar_index+1,20))
V2 = (T5<(1.07*T6))
T8 = ta.highest(V0,math.min(bar_index+1,{length}))
T9 = ta.lowest(V0,math.min(bar_index+1,{length}))
V3 = (T8<(1.03*T9))
V4 = ((V1 and V2) and V3)
T12 = ta.roc(close,1)
V5 = (V4 and (T12>=2))
plot(V4 ? 1 : 0,"trib_setup")
plot(V5 ? 1 : 0,"trib_entry")
""",
    "volume_trend_sentiment": """units = volume/10000
T0 = firstEma((volume==0?na:(close-open)/units),{length})
V0 = T0
T2 = firstEma(V0,{length})
V1 = (V0-T2)
T4 = ta.stdev(V1,{spread_length})
V2 = ((2*T4)==0?na:V1/(2*T4))
T6 = ta.sma(V2,{smoothing})
V3 = T6
plot(V2,"vts_value")
plot(V3,"vts_signal")
""",
    "hurst_pivot_cycles": """T0 = (not na(ta.pivotlow(low,{depth},{depth})))
V0 = T0
T2 = (not na(ta.pivotlow(low,(2*{depth}),(2*{depth}))))
V1 = T2
T4 = (not na(ta.pivotlow(low,(4*{depth}),(4*{depth}))))
V2 = T4
plot(V0 ? 1 : 0,"hpc_short")
plot(V1 ? 1 : 0,"hpc_medium")
plot(V2 ? 1 : 0,"hpc_long_cycle")
""",
    "fractal_leg_ratios": """T0 = turn(high,{stride})
V0 = T0
T2 = turn((-low),{stride})
V1 = T2
T4 = age(V0)
T5 = age(V1)
T6 = (T4-T5)
T7 = T6[1]
V2 = T7
V3 = ((V0 and (V2>0)) or (V1 and (V2<0)))
T10 = high[(2*{stride})]
T11 = low[(2*{stride})]
T12 = ((V0 and (V2>0)) ? T10 : T11)
V4 = T12
T14 = ta.valuewhen(V3,V4,4)
V5 = T14
T16 = ta.valuewhen(V3,V4,3)
V6 = T16
T18 = ta.valuewhen(V3,V4,2)
V7 = T18
T20 = ta.valuewhen(V3,V4,1)
V8 = T20
T22 = ta.valuewhen(V3,V4,0)
V9 = T22
T24 = math.abs(((V5-V6)==0?na:(V7-V6)/(V5-V6)))
V10 = T24
T26 = math.abs(((V5-V6)==0?na:(V6-V9)/(V5-V6)))
V11 = T26
T28 = math.abs(((V6-V7)==0?na:(V7-V8)/(V6-V7)))
V12 = T28
T30 = math.abs(((V7-V8)==0?na:(V8-V9)/(V7-V8)))
V13 = T30
plot(V10,"flr_xab")
plot(V11,"flr_xad")
plot(V12,"flr_abc")
plot(V13,"flr_bcd")
""",
    "volume_per_point": """V0 = ((high-low)==0?na:volume/(high-low))
T1 = ta.sma(V0,{length})
V1 = T1
plot(V0,"vpp_value")
plot(V1,"vpp_average")
""",
    "redk_bar_strength": """V0 = (high-low)
T1 = math.abs((close-open))
V1 = T1
T3 = close[1]
T4 = math.abs((close-T3))
V2 = T4
T6 = ta.highest(high,math.min(bar_index+1,2))
T7 = ta.lowest(low,math.min(bar_index+1,2))
V3 = (T6-T7)
T9 = ((close>=open) ? 1 : (-1))
V4 = T9
T11 = close[1]
T12 = ((close>=T11) ? 1 : (-1))
V5 = T12
T14 = nz((V0==0?na:V1/V0))
V6 = T14
V7 = ((200*(V0==0?na:(close-low)/V0))-100)
V8 = ((100*V4)*V6)
bodyUnits = V0==0?0:100000*V1/V0
T18 = stable(bodyUnits,{length})
V9 = (V4*T18)
T20 = ta.lowest(low,math.min(bar_index+1,2))
V10 = ((200*(V3==0?na:(close-T20)/V3))-100)
V11 = ((100*V5)*(V3==0?na:V2/V3))
T23 = scaled(V2,{length})
V12 = (V5*T23)
T25 = bar_index==0?high-low:math.max(high,close[1])-math.min(low,close[1])
rangeUnits = 100000*T25
T26 = scaled(rangeUnits,{length})
V13 = (V4*T26)
T28 = scaled(volume,{length})
T29 = nz(T28)
V14 = (V4*T29)
plot(V7,"rbs_position")
plot(V8,"rbs_balance")
plot(V9,"rbs_relative")
plot(V10,"rbs_position_two")
plot(V11,"rbs_move")
plot(V12,"rbs_relative_move")
plot(V13,"rbs_range_score")
plot(V14,"rbs_volume_score")
""",
    "rolling_quartiles": """T0 = linearQuartile(close,{length},25)
V0 = T0
T2 = linearQuartile(close,{length},50)
V1 = T2
T4 = linearQuartile(close,{length},75)
V2 = T4
V3 = (V2-V0)
plot(V0,"rqt_lower")
plot(V1,"rqt_median")
plot(V2,"rqt_upper")
plot(V3,"rqt_iqr")
""",
    "velocity_acceleration_jerk": """T0 = close[{length}]
V0 = (close-T0)
T2 = V0[{length}]
V1 = (V0-T2)
T4 = V1[{length}]
V2 = (V1-T4)
plot(V0,"vaj_velocity")
plot(V1,"vaj_acceleration")
plot(V2,"vaj_jerk")
""",
    "extreme_age_cross": """T0 = low[1]
T1 = ta.lowest(T0,math.min(bar_index+1,{length}))
T2 = low[{length}]
T3 = ta.lowest(T2,math.min(bar_index+1,{length}))
T4 = age(((low<T1) and (low<=T3)))
V0 = T4
T6 = high[1]
T7 = ta.highest(T6,math.min(bar_index+1,{length}))
T8 = high[{length}]
T9 = ta.highest(T8,math.min(bar_index+1,{length}))
T10 = age(((high>T7) and (high>=T9)))
V1 = T10
T12 = ta.crossover((V0-V1),0)
V2 = T12
T14 = ta.crossunder((V0-V1),0)
V3 = T14
plot(V0,"eac_bottom")
plot(V1,"eac_top")
plot(V2 ? 1 : 0,"eac_bull")
plot(V3 ? 1 : 0,"eac_bear")
""",
    "ema_high_cross": """T0 = firstEma(close,{length})
V0 = T0
T2 = ta.crossover((high-V0),0)
V1 = T2
T4 = ta.crossunder((high-V0),0)
V2 = T4
plot(V0,"ehc_line")
plot(V1 ? 1 : 0,"ehc_bull")
plot(V2 ? 1 : 0,"ehc_bear")
""",
    "volume_body_surge": """T0 = math.abs((close-open))
V0 = T0
T2 = ta.sma(volume,{length})
T3 = V0[1]
V1 = ((volume>(T2*{volume_factor})) and (V0>(T3*{body_factor})))
T5 = close[1]
V2 = (V1 and (close>T5))
T7 = close[1]
V3 = (V1 and (close<T7))
plot(V2 ? 1 : 0,"vbs_bull")
plot(V3 ? 1 : 0,"vbs_bear")
""",
    "rsi_pullback_memory": """T0 = ta.rsi(high,{length})
V0 = T0
T2 = ta.crossover((V0-50),0)
T3 = age((V0>=80))
V1 = (T2 and (T3<={memory}))
T5 = ta.crossunder((V0-50),0)
T6 = age((V0<=20))
V2 = (T5 and (T6<={memory}))
plot(V0,"rpm_value")
plot(V1 ? 1 : 0,"rpm_bull")
plot(V2 ? 1 : 0,"rpm_bear")
""",
    "price_deviation_reversal": """T0 = firstEma(close,{length})
T1 = firstEma(((100-(100*(close==0?na:T0/close)))*1.5),{smoothing})
V0 = T1
T3 = ta.sma(V0,{window})
V1 = T3
T5 = ta.stdev(V0,{window})
V2 = T5
V3 = (V1+(1.6*V2))
V4 = (V1-(1.6*V2))
plot(V0,"pdr_value")
plot(V1,"pdr_center")
plot(V3,"pdr_upper")
plot(V4,"pdr_lower")
""",
    "atr_price_distance": """T0 = ta.sma(close,{length})
T1 = math.abs((close-T0))
T2 = ta.atr({atr_length})
V0 = (T2==0?na:T1/T2)
plot(V0,"apd_distance")
""",
    "volume_spread_events": """T0 = volume[{length}]
V0 = (volume<T0)
V1 = ((close>open) and V0)
V2 = ((close<open) and V0)
T4 = volume[{length}]
V3 = (((close>open) and (volume>T4)) and (close==high))
T6 = volume[{length}]
V4 = (((close<open) and (volume>T6)) and (close==low))
plot(V1 ? 1 : 0,"vse_no_demand")
plot(V2 ? 1 : 0,"vse_no_supply")
plot(V3 ? 1 : 0,"vse_strong")
plot(V4 ? 1 : 0,"vse_weak")
""",
    "vix_spike_reversal": """T0 = ta.highest(close,math.min(bar_index+1,{length}))
V0 = T0
T2 = ta.lowest(close,math.min(bar_index+1,{length}))
V1 = T2
V2 = (100*(V0==0?na:(V0-low)/V0))
V3 = (100*(V1==0?na:(high-V1)/V1))
T6 = ta.highest(V2,math.min(bar_index+1,{window}))
T7 = ta.highest(V3,math.min(bar_index+1,{window}))
V4 = ((T6+T7)/2)
T9 = ta.crossunder((V2-V4),0)
V5 = T9
T11 = ta.crossunder((V3-V4),0)
V6 = T11
plot(V2,"vsr_drop")
plot(V3,"vsr_rise")
plot(V4,"vsr_threshold")
plot(V5 ? 1 : 0,"vsr_bull")
plot(V6 ? 1 : 0,"vsr_bear")
""",
    "dual_bollinger_average": """T0 = ta.sma(close,{length})
V0 = T0
T2 = ta.stdev(close,{length})
V1 = T2
V2 = (V0+(V1/2))
V3 = (V0-(V1/2))
V4 = (V0+V1)
V5 = (V0-V1)
plot(V0,"dba_center")
plot(V2,"dba_inner_high")
plot(V3,"dba_inner_low")
plot(V4,"dba_outer_high")
plot(V5,"dba_outer_low")
""",
    "exhaustion_rebound": """T0 = ta.atr({length})
T1 = ta.sma(T0,{smoothing})
T2 = nz(T1)
V0 = T2
T4 = fullHigh((low-(2*V0)),13)
V1 = nz(T4)
T6 = fullLow((low+(2*V0)),50)
V2 = nz(T6)
T8 = (V1+V2)
T9 = T8[1]
T10 = nz((T9*0.264))
V3 = T10
T12 = ta.sma(V3,{window})
T13 = nz(T12)
T14 = V0[1]
T15 = nz((T13+(T14*0.5)))
V4 = T15
V5 = (V4*0.86)
plot(V4,"erb_rebound")
plot(V5,"erb_scaled")
""",
    "volume_spike_rsi": """T0 = ta.rsi(close,{length})
V0 = T0
T2 = ta.sma(volume,{length})
V1 = (volume>(T2*{multiplier}))
T4 = V0[1]
V2 = ((V1 and (V0<=25)) and (T4>25))
T6 = V0[1]
V3 = ((V1 and (V0>=75)) and (T6<75))
plot(V0,"vsri_value")
plot(V2 ? 1 : 0,"vsri_bull")
plot(V3 ? 1 : 0,"vsri_bear")
""",
    "engulfing_sweeps": """T0 = low[1]
T1 = ta.lowest(T0,math.min(bar_index+1,{length}))
T2 = open[1]
V0 = ((low<T1) and (close>T2))
T4 = high[1]
T5 = ta.highest(T4,math.min(bar_index+1,{length}))
T6 = open[1]
V1 = ((high>T5) and (close<T6))
plot(V0 ? 1 : 0,"ens_bull")
plot(V1 ? 1 : 0,"ens_bear")
""",
    "dual_rsi_smoother": """T0 = ta.rsi(close,{fast})
T1 = ta.sma(T0,6)
T2 = math.max(0,math.min((((T1-50)*1.25)+50),100))
V0 = T2
T4 = ta.rsi(close,{slow})
T5 = ta.sma(T4,13)
T6 = math.max(0,math.min((((T5-50)*1.3)+50),100))
V1 = T6
plot(V0,"drsm_quick")
plot(V1,"drsm_smooth")
""",
    "three_bar_triangle": """T0 = high[1]
T1 = ta.highest(T0,math.min(bar_index+1,({depth}-1)))
T2 = high[{depth}]
T3 = low[1]
T4 = ta.lowest(T3,math.min(bar_index+1,({depth}-1)))
T5 = low[{depth}]
V0 = ((T1<T2) and (T4>T5))
T7 = close[1]
T8 = high[1]
V1 = (((V0 and (close>open)) and (close>T7)) and (close>T8))
T10 = close[1]
T11 = low[1]
V2 = (((V0 and (close<open)) and (close<T10)) and (close<T11))
plot(V1 ? 1 : 0,"tbt_bull")
plot(V2 ? 1 : 0,"tbt_bear")
""",
    "jim_berg_volatility": """T0 = ta.atr({length})
V0 = (2*T0)
T2 = ta.lowest(low,math.min(bar_index+1,{window}))
V1 = (T2+V0)
T4 = ta.highest(high,math.min(bar_index+1,{window}))
V2 = (T4-V0)
T6 = ta.highest((close-V0),math.min(bar_index+1,15))
V3 = T6
T8 = firstEma(high,13)
V4 = (T8+V0)
plot(V1,"jbv_entry")
plot(V2,"jbv_exit_line")
plot(V3,"jbv_stop")
plot(V4,"jbv_target")
""",
    "atr_caterpillar": """T0 = ta.sma(close,{length})
V0 = T0
T2 = ta.atr({length})
V1 = T2
V2 = (V0+V1)
V3 = (V0-V1)
V4 = (V0+(2*V1))
V5 = (V0-(2*V1))
plot(V0,"atcp_center")
plot(V2,"atcp_upper")
plot(V3,"atcp_lower")
plot(V4,"atcp_stop_high")
plot(V5,"atcp_stop_low")
""",
    "range_spike_ladder": """V0 = ((((open+high)+low)+close)/4)
T1 = bar_index==0?na:ta.tr
V1 = T1
T3 = ta.sma(V0,({length}*4))
V2 = T3
T5 = ta.sma(V1,({length}*4))
V3 = (4*T5)
V4 = (V2+V3)
V5 = (V2-V3)
T9 = ta.sma(V0,({length}*3))
V6 = T9
T11 = ta.sma(V1,({length}*3))
V7 = (3.2*T11)
V8 = (V6+V7)
V9 = (V6-V7)
plot(V8,"rsl_inner_high")
plot(V9,"rsl_inner_low")
plot(V4,"rsl_upper")
plot(V5,"rsl_lower")
""",
    "heikin_pivot_trail": """V0 = ((((open+high)+low)+close)/4)
float V1 = na
V1 := na(V1[1]) ? (open+close)/2 : (V1[1]+V0[1])/2
T3 = V0[1]
T4 = V1[1]
T5 = fullHigh(high,{depth})
T6 = ta.valuewhen(((T3>T4) and (V0<V1)),T5,0)
V2 = T6
T8 = V0[1]
T9 = V1[1]
T10 = fullLow(low,{depth})
T11 = ta.valuewhen(((T8<T9) and (V0>V1)),T10,0)
V3 = T11
float V4 = na
V4 := close<V4[1]?V2[1]:close>V4[1]?V3[1]:0
plot(V2,"hpt_peak")
plot(V3,"hpt_floor")
plot(V4<=0?V4[1]:V4,"hpt_stop")
""",
    "effective_velocity": """T0 = close[1]
T1 = firstEma((close-T0),{length})
T2 = firstEma(T1,{smoothing})
V0 = T2
plot(V0,"efv_velocity")
""",
    "volume_reversals": """V0 = (close-open)
T1 = volume[1]
T2 = volume[2]
V1 = ((volume<T1) and (volume>T2))
T4 = V0[1]
T5 = ta.highest(T4,math.min(bar_index+1,{depth}))
V2 = (((T5<0) and (V0>0)) and V1)
T7 = V0[1]
T8 = ta.lowest(T7,math.min(bar_index+1,{depth}))
V3 = (((T8>0) and (V0<0)) and V1)
plot(V2 ? 1 : 0,"vrev_bull")
plot(V3 ? 1 : 0,"vrev_bear")
""",
    "trend_sentiment": """T0 = close[1]
T1 = ((close>T0) ? 1 : 0)
T2 = ta.sma(T1,{length})
T3 = ta.sma(T2,{smoothing})
V0 = T3
plot(V0,"trse_value")
""",
    "z_trend_channel": """V0 = (((high+low)+close)/3)
T1 = ta.sma(V0,{length})
V1 = T1
T3 = ta.stdev(V0,{length})
V2 = T3
V3 = (V1+(2*V2))
V4 = (V1-(2*V2))
T7 = ta.ema((V2==0?na:(V0-V1)/V2),{smoothing})
V5 = T7
T9 = V5[1]
T10 = ta.ema((V5-T9),20)
V6 = T10
T12 = ta.crossover((V5+2),0)
V7 = (T12 and (V6>(-0.1)))
T14 = ta.crossunder((V5-2),0)
V8 = (T14 and (V6<0.1))
plot(V3,"ztc_upper")
plot(V4,"ztc_lower")
plot(V5,"ztc_score")
plot(V7 ? 1 : 0,"ztc_bull")
plot(V8 ? 1 : 0,"ztc_bear")
""",
    "cyclic_exhaustion": """T0 = close[4]
T1 = (not (close<T0))
T2 = age(T1)
V0 = T2
T4 = close[4]
T5 = (not (close>T4))
T6 = age(T5)
V1 = T6
V2 = ((V0>0) and ((V0%{length})==0))
V3 = ((V1>0) and ((V1%{length})==0))
V4 = ((V0>0) and ((V0%{secondary})==0))
V5 = ((V1>0) and ((V1%{secondary})==0))
plot(V2 ? 1 : 0,"cyex_buy")
plot(V3 ? 1 : 0,"cyex_sell")
plot(V4 ? 1 : 0,"cyex_buy_second")
plot(V5 ? 1 : 0,"cyex_sell_second")
""",
    "log_wilder_shift": """T0 = ta.rma(close,{length})
T1 = math.log(T0)
V0 = T1
T3 = V0[1]
T4 = V0[4]
V1 = (T3-T4)
plot(V1,"lws_value")
""",
    "support_resistance_trail": """T0 = ta.lowest(low,math.min(bar_index+1,{length}))
T1 = ta.valuewhen((low<=T0),low,0)
V0 = T1
T3 = ta.highest(high,math.min(bar_index+1,{length}))
T4 = ta.valuewhen((high>=T3),high,0)
V1 = T4
T6 = ratchet(close,V0)
V2 = T6
T8 = ratchet((-close),(-V1))
V3 = (-T8)
float V4 = na
V4 := close>V3[1]?1:close<V2[1]?-1:nz(V4[1],1)
T12 = ((V4>0) ? V2 : V3)
V5 = T12
plot(V2,"srt_support")
plot(V3,"srt_resistance")
plot(V4,"srt_direction")
plot(V5,"srt_line")
""",
    "volume_pump_wave": """T0 = ta.stdev(volume,{length})
V0 = T0
V1 = ((2*V0)==0?na:(volume+V0)/(2*V0))
T3 = ta.stdev(V1,{length})
V2 = (3*T3)
T5 = ta.crossover((V1-V2),0)
V3 = T5
plot(V1,"vpw_wave")
plot(V2,"vpw_limit")
plot(V3 ? 1 : 0,"vpw_burst")
plot(V3 and close>open?1:0,"vpw_pump")
plot(V3 and close<open?1:0,"vpw_dump")
""",
    "rolling_sharpe_oscillator": """T0 = close[1]
T1 = math.log((T0==0?na:close/T0))
V0 = T1
T3 = ta.sma(V0,{length})
T4 = ta.stdev(V0,{length})
T5 = math.sqrt(365)
V1 = ((T4==0?na:T3/T4)*T5)
T7 = ta.ema(V1,{smoothing})
V2 = T7
plot(V1,"rso_annualized")
plot(V2,"rso_value")
""",
    "volume_climax": """V0 = (high-low)
T1 = math.abs((close-open))
V1 = T1
T3 = ta.atr({length})
T4 = volume[3]
T5 = V0[1]
V2 = (((((V0==0?na:V1/V0)>=0.5) and (V0>=(2*T3))) and (volume>(2*T4))) and (V0>(2*T5)))
plot(V2 ? 1 : 0,"vcl_event")
""",
    "wilder_weighted_channel": """T0 = ta.atr({atr_length})
V0 = T0
T2 = ta.wma(high,{length})
V1 = (T2+(2*V0))
T4 = ta.wma(low,{length})
V2 = (T4-(2*V0))
V3 = (V1+(V0/2))
V4 = (V2-(V0/2))
plot(V1,"wwc_upper")
plot(V2,"wwc_lower")
plot(V3,"wwc_outer_high")
plot(V4,"wwc_outer_low")
""",
    "directional_sentiment_line": """T0 = ta.sma(high,{length})
V0 = T0
T2 = ta.sma(low,{length})
V1 = T2
T4 = ta.highest(V0,math.min(bar_index+1,{length}))
V2 = (close>T4)
T6 = ta.lowest(V1,math.min(bar_index+1,{length}))
V3 = (close<T6)
plot(V0,"dsl_upper")
plot(V1,"dsl_lower")
plot(V2 ? 1 : 0,"dsl_above")
plot(V3 ? 1 : 0,"dsl_below")
""",
    "donchian_wicks": """T0 = ta.valuewhen((close>open),high,0)
T1 = nz(T0)
V0 = T1
T3 = ta.valuewhen((close<open),low,0)
T4 = nz(T3)
V1 = T4
T6 = ta.highest(V0,math.min(bar_index+1,{length}))
V2 = T6
T8 = ta.lowest(V1,math.min(bar_index+1,{length}))
V3 = T8
V4 = (high>V2)
V5 = (low<V3)
plot(V2,"dcw_upper")
plot(V3,"dcw_lower")
plot(V4 ? 1 : 0,"dcw_top")
plot(V5 ? 1 : 0,"dcw_bottom")
""",
    "volume_star_reversal": """V0 = ((high-low)==0?na:(close-low)/(high-low))
T1 = math.abs((open-close))
V1 = ((high-low)==0?na:T1/(high-low))
T3 = ((high+low)/2)
T4 = T3[2]
V2 = T4
T6 = ta.sma(volume,{length})
T7 = volume[1]
T8 = volume[2]
T9 = V1[2]
T10 = V1[1]
V3 = (((((volume>T6) and (volume>T7)) and (volume>T8)) and (T9>0.5)) and (T10<0.3))
T12 = V0[2]
T13 = low[1]
T14 = low[2]
T15 = high[1]
T16 = high[2]
V4 = (((((V3 and (T12<0.4)) and (T13<T14)) and (T15<T16)) and (V0>0.6)) and (close>V2))
T18 = V0[2]
T19 = low[1]
T20 = low[2]
T21 = high[1]
T22 = high[2]
V5 = (((((V3 and (T18>0.6)) and (T19>T20)) and (T21>T22)) and (V0<0.4)) and (close<V2))
plot(V4 ? 1 : 0,"vsrvs_morning")
plot(V5 ? 1 : 0,"vsrvs_evening")
""",
    "centered_candles": """V0 = ((high+low)/2)
T1 = ta.sma((high-V0),{length})
V1 = T1
T3 = ta.sma((low-V0),{length})
V2 = T3
T5 = ta.sma((close-V0),{length})
V3 = T5
plot(V1,"cent_upper")
plot(V2,"cent_lower")
plot(V3,"cent_settlement")
""",
    "closing_volume_filter": """T0 = ta.atr({length})
V0 = (T0*0.2)
T2 = close[1]
T3 = math.abs((close-T2))
V1 = T3
T5 = V1[1]
V2 = ((V1<=V0) and (T5<=V0))
T7 = ta.sma(volume,20)
T8 = volume[1]
T9 = ta.sma(T8,3)
T10 = ta.sma(volume,50)
V3 = ((volume>0) and (((volume>=(T7*1.5)) or (volume>=(T9*1.5))) or (volume>=(T10*1.5))))
T12 = close[1]
V4 = (V3 and ((close>T12) or (close>=(high-((high-low)*0.25)))))
plot(V2 ? 1 : 0,"cvf_quiet")
plot(V4 ? 1 : 0,"cvf_pressure")
""",
    "elder_impulse_snapshot": """T0 = firstEma(close,12)
T1 = firstEma(close,26)
V0 = (T0-T1)
T3 = firstEma(close,60)
T4 = firstEma(close,130)
V1 = (T3-T4)
T6 = firstEma(V0,9)
V2 = (V0-T6)
T8 = firstEma(V1,45)
V3 = (V1-T8)
T10 = firstEma(close,{length})
V4 = T10
T12 = firstEma(close,({length}*5))
V5 = T12
T14 = V2[1]
T15 = V3[1]
T16 = V4[1]
T17 = V5[1]
V6 = ((((V2>T14) and (V3>T15)) and (V4>T16)) and (V5>T17))
T19 = V2[1]
T20 = V3[1]
T21 = V4[1]
T22 = V5[1]
V7 = ((((V2<T19) and (V3<T20)) and (V4<T21)) and (V5<T22))
plot(V6 ? 1 : 0,"eis_bull")
plot(V7 ? 1 : 0,"eis_bear")
""",
    "candle_range_reversal": """T0 = close[{lag_bars}]
T1 = open[{lag_bars}]
T2 = low[{lag_bars}]
T3 = close[{lag_bars}]
V0 = (((T0<T1) and (low<T2)) and (close>T3))
T5 = close[{lag_bars}]
T6 = open[{lag_bars}]
T7 = high[{lag_bars}]
T8 = close[{lag_bars}]
V1 = (((T5>T6) and (high>T7)) and (close<T8))
plot(V0 ? 1 : 0,"crr_bull")
plot(V1 ? 1 : 0,"crr_bear")
""",
    "volume_momentum_index": """T0 = close[{length}]
V0 = (close-T0)
T2 = math.abs(V0)
T3 = ta.ema(T2,{length})
T4 = math.max(T3,1e-07)
V1 = (T4==0?na:V0/T4)
T6 = close[1]
T7 = close[1]
T8 = ((close<T7) ? (-1) : 0)
T9 = ((close>T6) ? 1 : T8)
T10 = ta.ema(volume,{length})
T11 = math.max(T10,1e-07)
V2 = (T9*(T11==0?na:volume/T11))
T13 = math.abs(V2)
T14 = ta.ema((V1*(1+(0.75*((1+T13)==0?na:V2/(1+T13))))),{smoothing})
V3 = T14
T16 = math.abs(V3)
T17 = fullHigh(T16,{window})
T18 = math.max(T17,1e-07)
V4 = (100*(T18==0?na:V3/T18))
T20 = ta.ema(V4,{smoothing})
T21 = ta.ema(T20,{smoothing})
V5 = T21
T23 = ta.ema(V5,9)
V6 = T23
plot(V5,"vmi_value")
plot(V6,"vmi_signal")
""",
    "roc_candles": """T0 = ta.roc(open,{length})
V0 = T0
T2 = ta.roc(high,{length})
V1 = T2
T4 = ta.roc(low,{length})
V2 = T4
T6 = ta.roc(close,{length})
V3 = T6
plot(V0,"rocc_opening")
plot(V1,"rocc_peak")
plot(V2,"rocc_floor")
plot(V3,"rocc_settlement")
""",
    "donchian_percent": """T0 = scaled(close,{length})
V0 = T0
T2 = ta.sma(V0,{smoothing})
T2missing = ta.highest(na(V0)?1:0,{smoothing})
V1 = T2missing>0?na:T2
T4 = ta.sma(V0,13)
T4missing = ta.highest(na(V0)?1:0,13)
V2 = T4missing>0?na:T4
plot(V0,"dcp_position")
plot(V1,"dcp_value")
plot(V2,"dcp_signal")
""",
    "pivot_ema_separation": """V0 = (((high+low)+close)/3)
T1 = firstEma(V0,{fast})
T2 = firstEma(V0,{slow})
V1 = (10*(V0==0?na:(T1-T2)/V0))
plot(V1,"pes_value")
""",
    "consecutive_gap_displacement": """T0 = low[{delay}]
T1 = high[({delay}+2)]
T2 = low[({delay}+1)]
T3 = high[({delay}+3)]
V0 = ((T0>T1) and (T2>T3))
T5 = high[{delay}]
T6 = low[({delay}+2)]
T7 = high[({delay}+1)]
T8 = low[({delay}+3)]
V1 = ((T5<T6) and (T7<T8))
plot(V0 ? 1 : 0,"cgd_bull")
plot(V1 ? 1 : 0,"cgd_bear")
""",
    "true_range_quarter_channel": """T0 = ta.sma(close,{window})
V0 = T0
T2 = ta.atr({length})
V1 = T2
V2 = (V0+V1)
V3 = (V0-V1)
V4 = (close>(V0+(V1/2)))
V5 = (close<(V0-(V1/2)))
plot(V2,"trqc_upper")
plot(V3,"trqc_lower")
plot(V4 ? 1 : 0,"trqc_bull")
plot(V5 ? 1 : 0,"trqc_bear")
""",
    "stopping_volume": """V0 = (close-open)
T1 = ta.sma(volume,{length})
V1 = ((volume>(T1*1.49)) and (V0>0))
V2 = (V1 and (((open-low)==0?na:V0/(open-low))<0.3))
V3 = (V1 and (((high-close)==0?na:V0/(high-close))<0.3))
plot(V2 ? 1 : 0,"svf_bottom")
plot(V3 ? 1 : 0,"svf_top")
""",
    "bermaui_bands": """T0 = ta.sma(close,{length})
V0 = T0
T2 = ta.stdev(V0,{length})
V1 = T2
T4 = ta.highest(V1,math.min(bar_index+1,{length}))
T5 = ta.highest(V1,math.min(bar_index+1,{length}))
T6 = ta.lowest(V1,math.min(bar_index+1,{length}))
V2 = ((T5-T6)==0?na:(T4-V1)/(T5-T6))
plot(V0,"berm_center")
plot(V2,"berm_index")
""",
    "popgun_pattern": """T0 = high[({depth}+1)]
T1 = high[{depth}]
T2 = low[({depth}+1)]
T3 = low[{depth}]
V0 = ((T0>=T1) and (T2<=T3))
T5 = high[{depth}]
T6 = low[{depth}]
V1 = ((V0 and (high>=T5)) and (low<=T6))
plot(V1 ? 1 : 0,"pgp_trigger")
""",
    "body_swing_oscillator": """T0 = firstEma((close-open),{length})
V0 = T0
T2 = math.abs(V0)
T3 = firstEma(T2,(10*{length}))
V1 = T3
V2 = (-V1)
V3 = V1
plot(V0,"bso_value")
plot(V2,"bso_lower")
plot(V3,"bso_upper")
""",
    "triple_momentum": """T0 = ta.roc(close,{fast})
T1 = ta.roc(close,{medium})
T2 = ta.roc(close,{slow})
V0 = ((T0+T1)+T2)
T4 = ta.crossover((V0-4),0)
V1 = T4
T6 = ta.crossunder((V0+1),0)
V2 = T6
plot(V0,"trmom_value")
plot(V1 ? 1 : 0,"trmom_bull")
plot(V2 ? 1 : 0,"trmom_bear")
""",
    "pipe_reversals": """V0 = ((high+low)/2)
T1 = bar_index==0?na:ta.tr
V1 = T1
T3 = V1[1]
T4 = math.max(V1,T3)
T5 = ta.sma(V1,{length})
V2 = (T4>T5)
T7 = low[1]
T8 = math.abs((low==0?na:(low-T7)/low))
T9 = (high-low)
T10 = T9[1]
T11 = high[1]
T12 = ta.sma(V0,10)
T13 = V0[1]
T14 = ta.sma(V0,10)
T15 = T14[1]
V3 = ((((((V2 and (close>open)) and (T8<=0.05)) and (high>((0.4*T10)+low))) and (T11>((0.2*(high-low))+low))) and (V0<T12)) and (T13<T15))
T17 = high[1]
T18 = math.abs((high==0?na:(high-T17)/high))
T19 = (high-low)
T20 = T19[1]
T21 = low[1]
T22 = ta.sma(V0,{length})
T23 = V0[1]
T24 = ta.sma(V0,{length})
T25 = T24[1]
V4 = ((((((V2 and (close<open)) and (T18<=0.05)) and (low<(high-(0.4*T20)))) and (T21<(high-(0.2*(high-low))))) and (V0>T22)) and (T23>T25))
T27 = (V3 and not V3[1])
V5 = T27
T29 = (V4 and not V4[1])
V6 = T29
plot(V5[1] and close>high[1] and close>open ? 1 : 0,"pipev_bull")
plot(V6[1] and close<low[1] and close<open ? 1 : 0,"pipev_bear")
""",
    "predictive_weighted_average": """V0 = ((((open+high)+low)+close)/4)
T1 = ta.wma(V0,{length})
V1 = T1
T3 = ta.wma(V1,{length})
V2 = ((2*V1)-T3)
T5 = V2[1]
T6 = V2[2]
V3 = ((((5*V2)+(3*T5))+(2*T6))/10)
plot(V2,"pwa_prediction")
plot(V3,"pwa_trigger")
valid = V2>V3 and V2>V2[1]
plot(math.max(V2,V3),"pwa_line")
plot(valid and not valid[1]?1:0,"pwa_entry")
plot(not valid and valid[1]?1:0,"pwa_exit_signal")
""",
    "intrabar_excursions": """T0 = close[1]
V0 = T0
T2 = ((high>V0) ? (100*(V0==0?na:(high-V0)/V0)) : 0)
V1 = T2
T4 = ((low<V0) ? (100*(V0==0?na:(low-V0)/V0)) : 0)
V2 = T4
V3 = (V1>={threshold})
V4 = (V2<=(-{threshold}))
plot(V1,"iex_rise")
plot(V2,"iex_drop")
plot(V3 ? 1 : 0,"iex_surge")
plot(V4 ? 1 : 0,"iex_decline")
""",
    "long_short_momentum": """T0 = close[{long_length}]
V0 = (close-T0)
T2 = close[{short_length}]
V1 = (close-T2)
V2 = (V0-V1)
plot(V0,"lsm_long_move")
plot(V1,"lsm_short_move")
plot(V2,"lsm_spread")
""",
    "nested_rsi": """T0 = ta.rsi(close,{length})
V0 = T0
T2 = ta.rsi(V0,{length})
V1 = T2
T4 = ta.rsi(V1,{length})
V2 = T4
plot(V0,"nrsi_base")
plot(V1,"nrsi_double")
plot(V2,"nrsi_triple")
""",
    "true_range_momentum_volume": """T0 = bar_index==0?na:ta.tr
T1 = ta.sma(T0,{length})
T2 = ta.sma(volume,{length})
V0 = (T1*T2)
T4 = close[{length}]
V1 = (1000*(V0==0?na:(close-T4)/V0))
T6 = ta.sma(V1,{smoothing})
V2 = T6
plot(V1,"trmv_value")
plot(V2,"trmv_signal")
""",
    "exponential_deviation_width": """T0 = firstEma(close,{length})
V0 = T0
T2 = math.abs((V0-close))
T3 = firstEma(T2,{length})
V1 = T3
V2 = (4*(V0==0?na:V1/V0))
plot(V2,"edw_width")
""",
    "momentum_burst": """T0 = ta.roc(close,1)
V0 = T0
T2 = volume[1]
V1 = ((V0>={threshold}) and (volume>T2))
T4 = volume[1]
V2 = ((V0<=(-{threshold})) and (volume>T4))
T6 = ta.sma(close,7)
V3 = T6
T8 = ta.sma(close,{length})
V4 = T8
V5 = (V3>(1.05*V4))
V6 = (V3<(0.95*V4))
plot(V1 ? 1 : 0,"mburst_bull")
plot(V2 ? 1 : 0,"mburst_bear")
plot(V5 ? 1 : 0,"mburst_positive_trend")
plot(V6 ? 1 : 0,"mburst_negative_trend")
""",
    "kijun_oscillator": """T0 = ta.highest(high,math.min(bar_index+1,{length}))
T1 = ta.lowest(low,math.min(bar_index+1,{length}))
V0 = ((T0+T1)/2)
V1 = ((close+V0)==0?na:(close-V0)/(close+V0))
plot(V1,"kjo_value")
""",
    "pi_cycle_zscore": """T0 = firstEma(close,{fast})
T1 = firstEma(close,{slow})
V0 = (T1==0?na:T0/T1)
T3 = ((V0-ta.sma(V0,{length}))/ta.stdev(V0,{length}))
T4 = math.max((-2.99),math.min(T3,2.99))
V1 = T4
plot(V1,"picz_value")
""",
    "flow_weighted_volume_oscillator": """T0 = fullLow(volume,{length})
V0 = T0
T2 = fullHigh(volume,{length})
V1 = (100*(((T2-V0)+1e-10)==0?na:(volume-V0)/((T2-V0)+1e-10)))
T4 = ((close>open) ? V1 : (-V1))
T5 = ta.ema(T4,{smoothing})
V2 = T5
T7 = fullHigh(V2,{length})
T8 = fullLow(V2,{length})
V3 = ((T7+T8)/2)
T10 = ta.ema((V2-V3),{signal})
V4 = T10
plot(V2,"fwvo_flow")
plot(V4,"fwvo_value")
""",
    "atr_momentum": """T0 = ta.atr({fast})
V0 = T0
T2 = ta.atr({slow})
V1 = T2
V2 = (V0>V1)
plot(V0,"atrm_quick")
plot(V1,"atrm_base")
plot(V2 ? 1 : 0,"atrm_expanding")
""",
    "jkk_ranging_filter": """T0 = firstEma(close,{fast})
T1 = firstEma(close,{slow})
T2 = math.abs((T0-T1))
V0 = T2
T4 = ta.atr({atr_length})
V1 = T4
V2 = (V1==0?na:V0/V1)
plot(V0,"jkk_distance")
plot(V1,"jkk_unit")
plot(V2,"jkk_relative")
""",
    "price_acceleration_convergence": """T0 = ta.rsi(close,{length})
T1 = ta.rsi(T0,{length})
T2 = ta.rsi(T1,{length})
V0 = T2
T4 = ta.rma(V0,{fast})
V1 = (T4-50)
T6 = ta.rma(V0,{slow})
V2 = (T6-50)
V3 = (2*(V1-V2))
plot(V1,"pacd_quick")
plot(V2,"pacd_smooth")
plot(V3,"pacd_value")
""",
    "volume_volatility_strength": """T0 = firstEma(close,{length})
T1 = ta.atr({length})
V0 = (T1==0?na:(close-T0)/T1)
T3 = firstEma(volume,{length})
V1 = (V0*(T3==0?na:volume/T3))
plot(V1,"vvstr_value")
""",
    "range_strength_oscillator": """T0 = close[{period}]
T1 = ta.sma((close-T0),{length})
T2 = ta.sma((high-low),{length})
V0 = (T2==0?na:T1/T2)
T4 = ta.sma(V0,{smoothing})
V1 = T4
plot(V0,"rstr_value")
plot(V1,"rstr_signal")
""",
    "candle_spread_oscillator": """T0 = ta.hma(((high-low)==0?na:(close-open)/(high-low)),{length})
V0 = T0
T3 = ta.crossover(V0,0)
V2 = T3
T5 = ta.crossunder(V0,0)
V3 = T5
plot(V0,"cso_value")
plot(V2 ? 1 : 0,"cso_bull")
plot(V3 ? 1 : 0,"cso_bear")
""",
    "waters_williams_accumulation": """V0 = (50*((high-low)==0?na:(((high-open)+close)-low)/(high-low)))
T1 = ta.sma(V0,{length})
V1 = T1
plot(V0,"wwa_raw")
plot(V1,"wwa_signal")
""",
    "normalized_ema_cycle": """T0 = ta.ema(close*10000,{fast})
T1 = ta.ema(close*10000,{slow})
V0 = (T0-T1)
T3 = V0[1]
T4 = fullLow(T3,{length})
V1 = T4
T6 = V0[1]
T7 = fullHigh(T6,{length})
V2 = (100*((T7-V1)==0?na:(V0-V1)/(T7-V1)))
V3 = (open+(V2/100))
T10 = ta.hma(V2,3)
V4 = T10
T12 = ta.crossover((V2-25),0)
T13 = V0[1]
T14 = ta.crossover((close-V3),0)
T15 = V3[1]
T16 = V4[1]
V5 = (((T12 and (V0>T13)) or (T14 and (V3>T15))) and (V4>=T16))
T18 = ta.crossunder((V2-75),0)
T19 = V0[1]
T20 = ta.crossunder((close-V3),0)
T21 = V3[1]
T22 = V4[1]
V6 = (((T18 and (V0<T19)) or (T20 and (V3<T21))) and (V4<T22))
plot(V2,"nec_value")
plot(V5 ? 1 : 0,"nec_bull")
plot(V6 ? 1 : 0,"nec_bear")
""",
    "volatility_zscore": """T0 = ta.atr({atr_length})
V0 = T0
T2 = ((V0-ta.sma(V0,{length}))/ta.stdev(V0,{length}))
T3 = nz(T2)
V1 = T3
plot(V1,"volz_value")
""",
    "laguerre_filter": """V0 = ((high+low)/2)
float V1 = na
V1 := 0.8*V0+0.2*nz(V1[1])
T3 = pole(V1,0.8)
V2 = T3
T5 = pole(V2,0.8)
V3 = T5
T7 = pole(V3,0.9)
V4 = T7
V5 = ((((V1+({weight}*V2))+({weight}*V3))+V4)/(2+(2*{weight})))
plot(V5,"lagf_value")
""",
    "trend_shift_events": """T0 = ta.rsi(close,15)
V0 = T0
T2 = stable(V0*100000,15)
T3 = ta.sma(T2,3)
missK = ta.highest(na(T2)?1:0,3)
V1 = missK>0?na:T3
T5 = ta.sma(V1,3)
missD = ta.highest(na(V1)?1:0,3)
V2 = missD>0?na:T5
T7 = ta.sma(volume,20)
T8 = age((volume>T7))
V3 = (T8<={memory})
diff10 = V1-V2
T10 = not na(diff10[1]) and diff10>0 and diff10[1]<=0
T11 = age(T10)
T12 = ta.crossover((V0-20),0)
T13 = age(T12)
diff14 = V1-20
T14 = not na(diff14[1]) and diff14>0 and diff14[1]<=0
diff15 = V2-20
T15 = not na(diff15[1]) and diff15>0 and diff15[1]<=0
T16 = age((T14 or T15))
V4 = (((T11<={memory}) and (T13<={memory})) and (T16<={memory}))
diff18 = V1-V2
T18 = not na(diff18[1]) and diff18<0 and diff18[1]>=0
T19 = age(T18)
T20 = ta.crossunder((V0-80),0)
T21 = age(T20)
diff22 = V1-80
T22 = not na(diff22[1]) and diff22<0 and diff22[1]>=0
diff23 = V2-80
T23 = not na(diff23[1]) and diff23<0 and diff23[1]>=0
T24 = age((T22 or T23))
V5 = (((T19<={memory}) and (T21<={memory})) and (T24<={memory}))
T26 = ((V3 and V4) and not (V3 and V4)[1])
V6 = T26
T28 = ((V3 and V5) and not (V3 and V5)[1])
V7 = T28
plot(V6 ? 1 : 0,"tse_bull")
plot(V7 ? 1 : 0,"tse_bear")
""",
    "pivot_structure_events": """T0 = lastHigh(high,{depth},{depth})
V0 = T0
T2 = lastHigh((-low),{depth},{depth})
V1 = (-T2)
T4 = V0[1]
V2 = (V0>T4)
T6 = V0[1]
V3 = (V0<T6)
T8 = V1[1]
V4 = (V1>T8)
T10 = V1[1]
V5 = (V1<T10)
plot(V2 ? 1 : 0,"pse_higher_high")
plot(V3 ? 1 : 0,"pse_lower_high")
plot(V4 ? 1 : 0,"pse_higher_low")
plot(V5 ? 1 : 0,"pse_lower_low")
""",
    "dual_volume_rma_bands": """V0 = ((((high+low)+close)*volume)/3)
T1 = ta.rma(V0,{fast})
T2 = ta.rma(volume,{fast})
V1 = (T2==0?na:T1/T2)
T4 = ta.rma(V0,{slow})
T5 = ta.rma(volume,{slow})
V2 = (T5==0?na:T4/T5)
V3 = ((V1+V2)/2)
T8 = ta.atr({atr_length})
V4 = (2*T8)
V5 = (V3+V4)
V6 = (V3-V4)
plot(V1,"dvr_quick")
plot(V2,"dvr_smooth")
plot(V5,"dvr_upper")
plot(V6,"dvr_lower")
""",
    "confirmed_pivot_breakout": """T0 = lastHigh(high,{depth},{depth})
V0 = T0
T2 = lastHigh((-low),{depth},{depth})
V1 = (-T2)
T4 = ta.crossover((close-V0),0)
V2 = T4
T6 = ta.crossunder((close-V1),0)
V3 = T6
plot(V0,"cpb_peak")
plot(V1,"cpb_floor")
plot(V2 ? 1 : 0,"cpb_bull")
plot(V3 ? 1 : 0,"cpb_bear")
""",
    "hull_swing_points": """T0 = ta.hma(high,{length})
V0 = T0
T2 = ta.hma(low,{length})
V1 = T2
T4 = ta.highest(V0,math.min(bar_index+1,{window}))
V2 = T4
T6 = ta.lowest(V1,math.min(bar_index+1,{window}))
V3 = T6
V4 = (V2==V0)
V5 = (V3==V1)
plot(V2,"hsp_peak")
plot(V3,"hsp_floor")
plot(V4 ? 1 : 0,"hsp_top")
plot(V5 ? 1 : 0,"hsp_bottom")
""",
    "volume_spike_direction": """T0 = ta.highest(volume,math.min(bar_index+1,{length}))
V0 = (80*(T0==0?na:volume/T0))
T2 = firstEma(V0,21)
V1 = (V0-T2)
T4 = ta.highest(V1,math.min(bar_index+1,{length}))
V2 = ((V1>0) and (V1>=(T4/2)))
V3 = (V2 and (close>open))
V4 = (V2 and (close<open))
plot(V1,"vspd_surprise")
plot(V3 ? 1 : 0,"vspd_bull")
plot(V4 ? 1 : 0,"vspd_bear")
""",
    "volume_exhaustion": """T0 = ta.hma(volume,{length})
V0 = T0
T2 = ta.hma(V0,{length})
V1 = (V0-T2)
T4 = ta.highest(V1,math.min(bar_index+1,{length}))
T5 = ta.lowest(V1,math.min(bar_index+1,{length}))
T6 = firstEma((T4-T5),{length})
V2 = T6
V3 = (100*(V2==0?na:V1/V2))
T9 = ((V3>0) ? V3 : 0)
V4 = T9
plot(V4,"vex_value")
""",
    "redk_williams_channel": """T0 = ta.highest(high,math.min(bar_index+1,{length}))
T1 = ta.lowest(low,math.min(bar_index+1,{length}))
V0 = ((T0+T1)/2)
T3 = ta.atr({atr_length})
V1 = (2.236*T3)
V2 = (V0+V1)
V3 = (V0-V1)
plot(V0,"rwc_center")
plot(V2,"rwc_upper")
plot(V3,"rwc_lower")
""",
    "median_deviation_channel": """T0 = ta.percentile_nearest_rank(close,{length},50)
V0 = T0
T2 = ta.dev(close,{length})
V1 = T2
V2 = (V0+V1)
V3 = (V0-V1)
plot(V0,"mdc_center")
plot(V2,"mdc_upper")
plot(V3,"mdc_lower")
""",
    "market_forecast_cluster": """T0 = ta.stoch(close,high,low,math.min(bar_index+1,{length}))/100
T1 = ta.sma((100*T0),5)
V0 = T1
T3 = ta.stoch(close,high,low,math.min(bar_index+1,3))/100
T4 = ta.sma((100*T3),2)
V1 = T4
T6 = low[1]
T7 = math.min(low,T6)
T8 = high[1]
T9 = ta.highest(T8,math.min(bar_index+1,3))
T10 = math.max(high,T9)
T11 = fullLow(low,4)
V2 = (100*((T10-T11)==0?na:(close-T7)/(T10-T11)))
V3 = (((V2<=20) and (V0<=20)) and (V1<=20))
V4 = (((V2>=80) and (V0>=80)) and (V1>=80))
plot(V0,"mfc_intermediate")
plot(V1,"mfc_near")
plot(V2,"mfc_momentum")
plot(V3 ? 1 : 0,"mfc_bull")
plot(V4 ? 1 : 0,"mfc_bear")
""",
    "adaptive_super_smoother": """T0 = close[1]
T1 = ta.stdev((close-T0),{length})
V0 = T1
T3 = ta.sma(V0,{length})
V1 = T3
T5 = nz(((1.5*V1)==0?na:(V0-(0.25*V1))/(1.5*V1)))
T6 = math.max(0,math.min(T5,1))
V2 = T6
V3 = (50-(36*V2))
float V4 = na
V4 := na(V4[1])?close:V4[1]+2*(close-V4[1])/(V3+1)
T11 = twoPole(V4)
V5 = T11
T13 = close[10]
T14 = math.abs((close-T13))
T15 = close[1]
T16 = math.abs((close-T15))
T17 = ta.sma(T16,10)
T18 = nz(((10*T17)==0?na:T14/(10*T17)))
V6 = T18
V7 = (0.3+(0.7*V6))
V8 = ((V7*V4)+((1-V7)*V5))
plot(V4,"assm_adaptive")
plot(V5,"assm_smooth")
plot(V8,"assm_trend")
""",
    "guppy_group_oscillator": """T0 = firstEma(close,{fast})
T1 = firstEma(close,5)
T2 = firstEma(close,8)
T3 = firstEma(close,10)
T4 = firstEma(close,15)
V0 = (((((T0+T1)+T2)+T3)+T4)/5)
T6 = firstEma(close,30)
T7 = firstEma(close,35)
T8 = firstEma(close,40)
T9 = firstEma(close,50)
T10 = firstEma(close,{slow})
V1 = (((((T6+T7)+T8)+T9)+T10)/5)
V2 = (100*(close==0?na:(V0-V1)/close))
plot(V0,"ggo_quick")
plot(V1,"ggo_smooth")
plot(V2,"ggo_value")
""",
    "turbulence_alignment": """T0 = ta.sma(close,{length})
V0 = T0
T2 = ta.sma(close,(3*{length}))
V1 = T2
T4 = ta.sma(close,(6*{length}))
V2 = T4
V3 = ((V0>V1) and (V1>V2))
V4 = ((V0<V1) and (V1<V2))
plot(V0,"tal_quick")
plot(V1,"tal_medium")
plot(V2,"tal_slow")
plot(V3 ? 1 : 0,"tal_bull")
plot(V4 ? 1 : 0,"tal_bear")
""",
}


def study(name, params):
    return HEADER + STUDIES[name].format(**{**oracle.CASES[name]["defaults"], **params})


def validate(name, bars, runtime, root):
    case = oracle.CASES[name]
    src = dict(
        archive_sha256=SOURCES[name]["sha256"],
        runner=tv.sha(pine.PROJECT / "pinets.cjs"),
        version=pine.VERSIONS["pinets"],
        oracle=tv.sha(Path(oracle.__file__)),
    )
    passed = True
    for alt in (False, True):
        key = name + ("_alt" if alt else "")
        params = case["alternate"] if alt else {}
        spec = dict(
            id=key,
            name=name,
            params=params,
            outputs={col: col for col in case["outputs"]},
            signals=case["signals"],
            new_indicator=True,
            decimals=12,
        )
        code = study(name, params)

        def form(data):
            return oracle.reference(data, name, alt)

        def run(data):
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
