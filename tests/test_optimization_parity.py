"""Regression cases for the 202612 optimization project."""

import numpy as np
import pandas as pd
import pytest

import bamboo_ta as bta
from bamboo_ta.momentum.root_derivation_loop import _rmsd, _system
from bamboo_ta.trend.polynomial_regression_clustering import _kmeans_1d
from tools.benchmark_indicators import deterministic_benchmark_ohlcv


@pytest.mark.parametrize("window", [6, 25, 50])
def test_dynamic_zones_match_nearest_rank_slices(window: int) -> None:
    frame = deterministic_benchmark_ohlcv(100)
    result = bta.stochastic_momentum_index_mfi(
        frame.high,
        frame.low,
        frame.close,
        frame.volume,
        ma_type_smi=44,
        dynamic_zone_sample_length=window,
    )
    assert result.shape == (100, 8)
    for position, q in enumerate((0.9, 0.1, 0.5), start=3):
        expected = [
            result.iloc[end - window : end, 0].quantile(q, interpolation="nearest")
            for end in range(window, len(result) + 1)
        ]
        assert result.iloc[: window - 1, position].isna().all()
        np.testing.assert_array_equal(result.iloc[window - 1 :, position], expected)


@pytest.mark.parametrize("index", [range(35), range(35, 0, -1), np.arange(35) // 2])
def test_td_count_preserves_label_comparisons(index) -> None:
    close = pd.Series(np.arange(35, dtype=float), index=index)
    close.iloc[20:] *= -1
    result = bta.td_sequential(close, asint=True)
    for column, flags in zip(result, (close.diff(4) > 0, close.diff(4) < 0)):
        expected = []
        for i, active in enumerate(flags):
            window = flags.iloc[max(0, i - 12) : i + 1]
            false_labels = window.index[~window]
            count = (window.index > false_labels[-1]).sum() if len(false_labels) else len(window)
            expected.append(count if active else 0)
        np.testing.assert_array_equal(result[column], expected)


def test_root_loop_counts_missing_history_as_negative() -> None:
    prices = pd.Series([1.0, 3.0, np.nan, 2.0, 4.0])
    np.testing.assert_array_equal(_system(prices, 0, 2), [-3, -1, -3, -3, -1])
    np.testing.assert_allclose(
        _rmsd(prices, prices * 0, 2),
        [np.nan, np.sqrt(5), np.nan, np.nan, np.sqrt(10)],
        rtol=0,
        atol=1e-9,
    )


@pytest.mark.parametrize("repaint", [True, False])
def test_gaussian_warmup_and_missing_prices(repaint: bool) -> None:
    close = pd.Series([1.0, 4.0, 2.0, np.nan, 6.0, 3.0, 1.0])
    result = bta.nadaraya_watson_smoothers(close, bandwidth=2, lookback=3, repaint=repaint)
    weights = np.exp(-(np.arange(3) ** 2) / 8)
    expected = []
    for i in range(len(close)):
        sample = close.iloc[max(i - 2, 0) : i + 1].to_numpy()[::-1]
        w = weights[: len(sample)]
        expected.append(np.dot(w, sample) / (w.sum() if repaint else weights.sum()))
    np.testing.assert_allclose(result["nwe"], expected, atol=1e-9, rtol=0)


def test_cluster_ties_and_empty_centroids() -> None:
    centers, labels = _kmeans_1d(np.array([0.0, 3.0, 6.0]), 2, 1)
    np.testing.assert_array_equal(labels, [0, 0, 1])
    np.testing.assert_array_equal(centers, [1.5, 6.0])
    centers, labels = _kmeans_1d(np.ones(7), 4, 3)
    np.testing.assert_array_equal(labels, np.zeros(7))
    np.testing.assert_array_equal(centers, np.ones(4))


def test_ehlers_zero_denominator_and_first_weighted_bar() -> None:
    price = pd.Series([0.0, 0.0, 0.0, 0.0, 1.0, 2.0, 3.0, 4.0])
    result = bta.ehlers_fisher_stochastic_center_of_gravity(price, price, length=3)
    # First nonzero window has CG = 2 - 1/1 = 1, hence normalized CG = 1.
    smooth = np.array([0.0, 0.0, 0.0, 0.0, 0.4])
    expected = np.arctanh(1.98 * (smooth - 0.5))
    np.testing.assert_allclose(result.iloc[:5, 0], expected, rtol=0, atol=1e-9)
    pd.testing.assert_series_equal(result.iloc[:, 1], result.iloc[:, 0].shift(), check_names=False)


def test_vwap_cooldown_only_resets_on_accepted_signals() -> None:
    frame = deterministic_benchmark_ohlcv(450)
    result = bta.vwap_divergence(
        frame.high,
        frame.low,
        frame.close,
        frame.open,
        frame.volume,
        divergence_atr_multiplier=0.1,
        min_bars_between_signals=18,
    )
    for side, direction in (("bullish", 1), ("bearish", -1)):
        accepted = []
        last = -19
        for i in range(14, len(frame)):
            atr = result.atr.iat[i]
            window = frame.iloc[max(0, i - 19) : i + 1]
            span = window.high.max() - window.low.min()
            move = (
                frame.high.iat[i] - frame.low.iat[i - 5]
                if direction == 1
                else frame.high.iat[i - 5] - frame.low.iat[i]
            )
            if (
                direction * (frame.close.iat[i] - frame.close.iat[i - 1]) > 0
                and direction * (result.vwap.iat[i] - result.vwap.iat[i - 1]) < 0
                and move > atr * 0.1
                and all(
                    abs(frame.open.iat[j] - frame.close.iat[j - 1]) <= atr
                    for j in range(i - 5, i + 1)
                )
                and (i - last > 18 or (span > 2 * atr and i - last > 10))
            ):
                accepted.append(i)
                last = i
        assert accepted
        np.testing.assert_array_equal(np.flatnonzero(result[f"{side}_divergence"]), accepted)
