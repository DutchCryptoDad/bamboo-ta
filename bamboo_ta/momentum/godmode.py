"""Bamboo TA calculations for godmode."""

# -*- coding: utf-8 -*-
# godmode.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_ema,
    calculate_sma,
    calculate_rma,
    finalize_dataframe,
)


def _pine_rsi(source: pd.Series, length: int) -> pd.Series:
    """Pine-style RSI using Wilder's RMA smoothing."""
    delta = source.diff()
    upward = delta.clip(lower=0.0)
    downward = (-delta).clip(lower=0.0)

    average_up = calculate_rma(upward, length)
    average_down = calculate_rma(downward, length)

    rs = average_up / average_down.replace(0.0, np.nan)
    rsi = 100.0 - (100.0 / (1.0 + rs))
    rsi = rsi.where(~((average_down == 0.0) & (average_up > 0.0)), 100.0)
    rsi = rsi.where(~((average_up == 0.0) & (average_down > 0.0)), 0.0)

    return rsi


def _pine_tsi(source: pd.Series, short_length: int, long_length: int) -> pd.Series:
    """
    Pine-style TSI without scalar (returns approximately in [-1, 1]).
    """
    momentum = source.diff()
    double_smoothed_momentum = calculate_ema(
        calculate_ema(momentum, span=short_length),
        span=long_length,
    )
    double_smoothed_abs_momentum = calculate_ema(
        calculate_ema(momentum.abs(), span=short_length),
        span=long_length,
    )
    return double_smoothed_momentum / double_smoothed_abs_momentum.replace(0.0, np.nan)


def _tci(source: pd.Series, channel_length: int, average_length: int) -> pd.Series:
    """Trading Channel Index block from the original script."""
    ema_source = calculate_ema(source, span=channel_length)
    ema_abs_dev = calculate_ema((source - ema_source).abs(), span=channel_length)
    ci = (source - ema_source) / (0.025 * ema_abs_dev.replace(0.0, np.nan))
    return calculate_ema(ci, span=average_length) + 50.0


def _money_flow(
    source: pd.Series,
    volume: pd.Series,
    short_length: int,
) -> pd.Series:
    """
    Pine-compatible money-flow block from:
    rsi(sum(volume * (change(src) <= 0 ? 0 : src), n3),
        sum(volume * (change(src) >= 0 ? 0 : src), n3))
    """
    changed = source.diff()
    positive_flow = (volume * source.where(changed > 0.0, 0.0)).rolling(window=short_length).sum()
    negative_flow = (volume * source.where(changed < 0.0, 0.0)).rolling(window=short_length).sum()

    ratio = positive_flow / negative_flow.replace(0.0, np.nan)
    mfi_like = 100.0 - (100.0 / (1.0 + ratio))
    mfi_like = mfi_like.where(~((negative_flow == 0.0) & (positive_flow > 0.0)), 100.0)
    mfi_like = mfi_like.where(~((positive_flow == 0.0) & (negative_flow > 0.0)), 0.0)
    return mfi_like


def _willy(source: pd.Series, average_length: int) -> pd.Series:
    """Williams-style normalized oscillator block from the script."""
    highest = source.rolling(window=average_length).max()
    lowest = source.rolling(window=average_length).min()
    return (60.0 * (source - highest) / (highest - lowest).replace(0.0, np.nan)) + 80.0


def _csi(
    source: pd.Series,
    hlc3_source: pd.Series,
    channel_length: int,
    average_length: int,
    short_length: int,
) -> pd.Series:
    # Script intentionally feeds src0 (hlc3) into TSI regardless of source passed to csi().
    rsi_component = _pine_rsi(source, short_length)
    tsi_component = (_pine_tsi(hlc3_source, channel_length, average_length) * 50.0) + 50.0
    return pd.concat([rsi_component, tsi_component], axis=1).mean(axis=1, skipna=False)


def _godmode_line(
    source: pd.Series,
    hlc3_source: pd.Series,
    volume: pd.Series,
    channel_length: int,
    average_length: int,
    short_length: int,
) -> pd.Series:
    return pd.concat(
        [
            _tci(source, channel_length, average_length),
            _csi(source, hlc3_source, channel_length, average_length, short_length),
            _money_flow(source, volume, short_length),
            _willy(source, average_length),
        ],
        axis=1,
    ).mean(axis=1, skipna=False)


def _tradition_line(
    source: pd.Series,
    volume: pd.Series,
    channel_length: int,
    average_length: int,
    short_length: int,
) -> pd.Series:
    return pd.concat(
        [
            _tci(source, channel_length, average_length),
            _money_flow(source, volume, short_length),
            _pine_rsi(source, short_length),
        ],
        axis=1,
    ).mean(axis=1, skipna=False)


def godmode(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    channel_length: int = 17,
    average_length: int = 6,
    short_length: int = 4,
    signal_length: int = 6,
    multi_exchange: bool = False,
    bitfinex_source: pd.Series | None = None,
    bitstamp_source: pd.Series | None = None,
    binance_source: pd.Series | None = None,
    coinbase_source: pd.Series | None = None,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Calculate Godmode 3.1 (GODMODE)."""
    min_period = max(channel_length, average_length, short_length, signal_length) + 1

    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    volume = verify_series(volume, min_period)
    offset = get_offset(offset)

    if high is None or low is None or close is None or volume is None:
        return None

    hlc3_source = (high + low + close) / 3.0

    if multi_exchange:
        required_sources = {
            "bitfinex_source": bitfinex_source,
            "bitstamp_source": bitstamp_source,
            "binance_source": binance_source,
            "coinbase_source": coinbase_source,
        }
        validated_sources: dict[str, pd.Series] = {}
        for source_name, source_series in required_sources.items():
            if source_series is None:
                raise ValueError(f"{source_name} is required when multi_exchange=True.")
            validated = verify_series(source_series, min_period)
            if validated is None:
                raise ValueError(
                    f"{source_name} must be a valid pd.Series with at least {min_period} rows."
                )
            validated_sources[source_name] = validated

        wt1 = pd.concat(
            [
                _godmode_line(
                    hlc3_source,
                    hlc3_source,
                    volume,
                    channel_length,
                    average_length,
                    short_length,
                ),
                _godmode_line(
                    validated_sources["bitfinex_source"],
                    hlc3_source,
                    volume,
                    channel_length,
                    average_length,
                    short_length,
                ),
                _godmode_line(
                    validated_sources["bitstamp_source"],
                    hlc3_source,
                    volume,
                    channel_length,
                    average_length,
                    short_length,
                ),
                _godmode_line(
                    validated_sources["binance_source"],
                    hlc3_source,
                    volume,
                    channel_length,
                    average_length,
                    short_length,
                ),
                _godmode_line(
                    validated_sources["coinbase_source"],
                    hlc3_source,
                    volume,
                    channel_length,
                    average_length,
                    short_length,
                ),
            ],
            axis=1,
        ).mean(axis=1, skipna=False)
    else:
        wt1 = _tradition_line(
            hlc3_source,
            volume,
            channel_length,
            average_length,
            short_length,
        )

    wt2 = calculate_sma(wt1, window=signal_length)
    wt_hist = calculate_ema((wt1 - wt2) * 2.0 + 50.0, span=short_length)
    caution = pd.Series(
        np.where(wt2 < 20.0, wt2 + 5.0, np.where(wt2 > 80.0, wt2 - 5.0, np.nan)),
        index=wt2.index,
        dtype=float,
    )

    mode_suffix = "MX" if multi_exchange else "TR"
    parameter_suffix = (
        f"{channel_length}_{average_length}_{short_length}_{signal_length}_{mode_suffix}"
    )

    columns = {
        f"GODMODE_{parameter_suffix}": wt1,
        f"GODMODEs_{parameter_suffix}": wt2,
        f"GODMODEh_{parameter_suffix}": wt_hist,
        f"GODMODE_CAUTION_{parameter_suffix}": caution,
    }
    if prefix:
        columns = {f"{prefix}_{name}": values for name, values in columns.items()}

    result = pd.DataFrame(columns)
    return finalize_dataframe(result, offset=offset, fillna=fillna)


godmode.__doc__ = """
Name:
    Godmode 3.1 (GODMODE)

Description:
    Pine Script conversion of the "Godmode3.1" oscillator by LazyBear/xSilas/Ni6HTH4wK/SNOW_CITY.
        The indicator combines four normalized components into a composite oscillator:
        TCI, CSI, money-flow pressure, and a Williams-style range component.
        In non-multi mode (default), it follows the script's `tradition(src0)` path:
        average(TCI, MF, RSI) computed on `hlc3`.
        In multi mode, it follows `wt1 = avg(godmode(src0), godmode(src1..src4))` and requires
        four externally supplied exchange source series equivalent to Pine `security()` outputs.

        https://www.tradingview.com/
        Original script title: Godmode3.1

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.godmode. See Description and More info for
    background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(channel_length, average_length, short_length, signal_length) + 1
    hlc3_source = (high + low + close) / 3.0
    wt1 = _tradition_line(hlc3_source, volume, channel_length, average_length, short_length)
    wt2 = calculate_sma(wt1, window=signal_length)
    wt_hist = calculate_ema((wt1 - wt2) * 2.0 + 50.0, span=short_length)
    caution = pd.Series(np.where(wt2 < 20.0, wt2 + 5.0, np.where(wt2 > 80.0, wt2 - 5.0, np.nan)), index=wt2.index, dtype=float)

Availability:
    Leading missing rows on the default reference input: 4
    (GODMODE_17_6_4_6_TR); 9 (GODMODEs_17_6_4_6_TR, GODMODEh_17_6_4_6_TR,
    GODMODE_CAUTION_17_6_4_6_TR).

Interpretation:
    Read GODMODE_17_6_4_6_TR alongside GODMODEs_17_6_4_6_TR on the same row. The individual
    fields are described below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - channel_length (int): CHANNEL window in bars. Default is 17.
    - average_length (int): AVERAGE window in bars. Default is 6.
    - short_length (int): SHORT window in bars. Default is 4.
    - signal_length (int): SIGNAL window in bars. Default is 6.
    - multi_exchange (bool): Enable the multi exchange option when true. Default is False.
    - bitfinex_source (pandas.Series | None): Optional aligned input for bitfinex source. Default is None.
    - bitstamp_source (pandas.Series | None): Optional aligned input for bitstamp source. Default is None.
    - binance_source (pandas.Series | None): Optional aligned input for binance source. Default is None.
    - coinbase_source (pandas.Series | None): Optional aligned input for coinbase source. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``GODMODE_17_6_4_6_TR``, ``GODMODEs_17_6_4_6_TR``, ``GODMODEh_17_6_4_6_TR``, ``GODMODE_CAUTION_17_6_4_6_TR``.

Column meaning + practical usage:
    GODMODE_17_6_4_6_TR:
        GODMODE 17 6 4 6 TR (Godmode 3.1 (GODMODE)). Access this field with
        result['GODMODE_17_6_4_6_TR'].
    GODMODEs_17_6_4_6_TR:
        GODMODEs 17 6 4 6 TR (Godmode 3.1 (GODMODE)). Access this field with
        result['GODMODEs_17_6_4_6_TR'].
    GODMODEh_17_6_4_6_TR:
        GODMODEh 17 6 4 6 TR (Godmode 3.1 (GODMODE)). Access this field with
        result['GODMODEh_17_6_4_6_TR'].
    GODMODE_CAUTION_17_6_4_6_TR:
        GODMODE CAUTION 17 6 4 6 TR (Godmode 3.1 (GODMODE)). Access this field with
        result['GODMODE_CAUTION_17_6_4_6_TR'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['GODMODE_17_6_4_6_TR', 'GODMODEs_17_6_4_6_TR', 'GODMODEh_17_6_4_6_TR', 'GODMODE_CAUTION_17_6_4_6_TR']
    df[columns] = bta.godmode(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Named result and individual column access
    result = bta.godmode(df['high'], df['low'], df['close'], df['volume'])
    df['custom_GODMODE_17_6_4_6_TR'] = result['GODMODE_17_6_4_6_TR']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.godmode(df['high'], df['low'], df['close'], df['volume']).add_prefix('godmode_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.godmode()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'GODMODE_17_6_4_6_TR']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("godmode", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.tradingview.com/
"""


def test():
    """Godmode 3.1 (GODMODE)."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["godmode"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
