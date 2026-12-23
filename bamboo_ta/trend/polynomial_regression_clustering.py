# -*- coding: utf-8 -*-
# polynomial_regression_clustering.py

import numpy as np
import pandas as pd

from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def _fmt(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return str(value)


def _kmeans_1d(data: np.ndarray, k: int, iterations: int) -> tuple[np.ndarray, np.ndarray]:
    n = data.size
    if n == 0:
        return np.array([], dtype=float), np.array([], dtype=int)

    min_val = float(np.min(data))
    max_val = float(np.max(data))
    step = (max_val - min_val) / float(k + 1)
    centroids = np.array([min_val + step * float(i + 1) for i in range(k)], dtype=float)
    assignments = np.zeros(n, dtype=int)

    for _ in range(iterations):
        changed = False

        for i in range(n):
            distances = np.abs(data[i] - centroids)
            best_cluster = int(np.argmin(distances))
            if assignments[i] != best_cluster:
                assignments[i] = best_cluster
                changed = True

        sums = np.zeros(k, dtype=float)
        counts = np.zeros(k, dtype=int)
        for i in range(n):
            c = assignments[i]
            sums[c] += data[i]
            counts[c] += 1

        for c in range(k):
            if counts[c] > 0:
                centroids[c] = sums[c] / float(counts[c])

        if not changed:
            break

    return centroids, assignments


def _poly_coefficients(
    x_data: np.ndarray,
    y_data: np.ndarray,
    degree: int,
    x_max: float,
) -> np.ndarray | None:
    n = x_data.size
    if n <= degree:
        return None

    x_norm = x_data / x_max
    x_mat = np.vander(x_norm, N=degree + 1, increasing=True)
    # Forming X.T @ X squares the condition number for narrow clusters.
    try:
        coefficients, _, _, _ = np.linalg.lstsq(x_mat, y_data, rcond=None)
    except np.linalg.LinAlgError:
        return None
    return coefficients


def _poly_predict(coefficients: np.ndarray | None, x: float, x_max: float) -> float:
    if coefficients is None:
        return np.nan
    x_norm = x / x_max
    powers = np.array([x_norm**i for i in range(coefficients.size)], dtype=float)
    return float(np.sum(coefficients * powers))


def polynomial_regression_clustering(
    high: pd.Series,
    low: pd.Series,
    k_clusters: int = 4,
    lookback: int = 250,
    max_iterations: int = 50,
    polynomial_degree: int = 2,
    extend_to_current: bool = True,
    project_future: int = 0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Polynomial Regression Clustering [LuxAlgo]."""
    k_clusters = min(max(int(k_clusters), 2), 20)
    lookback = max(int(lookback), 10)
    max_iterations = max(int(max_iterations), 1)
    polynomial_degree = min(max(int(polynomial_degree), 1), 5)
    project_future = max(int(project_future), 0)
    offset = get_offset(offset)

    min_period = lookback + 2
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)

    if high is None or low is None:
        return None

    hl2 = (high + low) / 2.0
    n = len(hl2)

    centroid_cols: dict[str, np.ndarray] = {
        f"prc_centroid_{i + 1}": np.full(n, np.nan, dtype=float) for i in range(k_clusters)
    }
    fit_cols: dict[str, np.ndarray] = {
        f"prc_fit_{i + 1}": np.full(n, np.nan, dtype=float) for i in range(k_clusters)
    }
    current_cluster_rank = np.full(n, np.nan, dtype=float)
    current_cluster_centroid = np.full(n, np.nan, dtype=float)
    current_cluster_fit = np.full(n, np.nan, dtype=float)
    current_cluster_projection = np.full(n, np.nan, dtype=float)

    x_max = float(lookback)
    x_current = float(lookback - 1)

    for i in range(lookback - 1, n):
        window = hl2.iloc[i - lookback + 1 : i + 1]
        price_data = window.iloc[::-1].to_numpy(dtype=float)  # Pine order: [0]=current

        centroids, assignments = _kmeans_1d(price_data, k_clusters, max_iterations)
        if centroids.size == 0:
            continue

        order = np.argsort(centroids)
        current_raw = int(assignments[0])
        current_rank = int(np.where(order == current_raw)[0][0]) + 1
        current_cluster_rank[i] = float(current_rank)

        for rank_pos, raw_idx in enumerate(order):
            rank = rank_pos + 1
            centroid_val = float(centroids[raw_idx])
            centroid_cols[f"prc_centroid_{rank}"][i] = centroid_val

            idxs = np.where(assignments == raw_idx)[0]
            x_vals = (lookback - 1 - idxs).astype(float)
            y_vals = price_data[idxs]

            if x_vals.size <= polynomial_degree + 1:
                continue

            coeffs = _poly_coefficients(x_vals, y_vals, polynomial_degree, x_max)
            if coeffs is None:
                continue

            fit_end_x = float(np.ceil(np.max(x_vals)))
            extrap_solid_x = x_current if extend_to_current else fit_end_x

            if x_current <= extrap_solid_x:
                fit_val = _poly_predict(coeffs, x_current, x_max)
                fit_cols[f"prc_fit_{rank}"][i] = fit_val

            if raw_idx == current_raw:
                current_cluster_centroid[i] = centroid_val
                current_cluster_fit[i] = _poly_predict(coeffs, x_current, x_max)
                final_x = max(extrap_solid_x, x_current + float(project_future))
                current_cluster_projection[i] = _poly_predict(coeffs, final_x, x_max)

    suffix = (
        f"{k_clusters}_{lookback}_{max_iterations}_{polynomial_degree}_"
        f"{int(bool(extend_to_current))}_{project_future}"
    )
    result_dict: dict[str, pd.Series] = {
        f"prc_current_cluster_rank_{suffix}": pd.Series(current_cluster_rank, index=hl2.index, dtype=float),
        f"prc_current_cluster_centroid_{suffix}": pd.Series(
            current_cluster_centroid, index=hl2.index, dtype=float
        ),
        f"prc_current_cluster_fit_{suffix}": pd.Series(current_cluster_fit, index=hl2.index, dtype=float),
        f"prc_current_cluster_projection_{suffix}": pd.Series(
            current_cluster_projection, index=hl2.index, dtype=float
        ),
    }

    for i in range(k_clusters):
        rank = i + 1
        result_dict[f"prc_centroid_{rank}_{suffix}"] = pd.Series(
            centroid_cols[f"prc_centroid_{rank}"], index=hl2.index, dtype=float
        )
        result_dict[f"prc_fit_{rank}_{suffix}"] = pd.Series(
            fit_cols[f"prc_fit_{rank}"], index=hl2.index, dtype=float
        )

    result = pd.DataFrame(result_dict, index=hl2.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")

    return finalize_dataframe(result, offset=offset, fillna=fillna)


polynomial_regression_clustering.__doc__ = """
Name:
    Polynomial Regression Clustering [LuxAlgo]

Description:
    Pine Script conversion of "Polynomial Regression Clustering [LuxAlgo]".
        The indicator applies 1D K-means clustering to `hl2` over a rolling lookback
        window, then fits a polynomial regression to each cluster and reports the
        cluster levels and current fitted values.

        Key Features:
        - K-means clustering of recent `hl2` values
        - Sorted cluster centroids (lowest to highest)
        - Per-cluster polynomial fit values at the current bar
        - Current-cluster rank, centroid, and optional projection value

        Based on TradingView script:
        "Polynomial Regression Clustering [LuxAlgo]"

Formula:
    1. Build rolling `price_data = hl2[0..lookback-1]` in Pine order (current to oldest).
        2. Run K-means with evenly spaced centroid initialization across data range.
        3. For each cluster, fit polynomial coefficients:
        Solve the least-squares problem X beta ≈ Y directly with normalized x in [0, 1].
        4. Evaluate fitted value at current x = lookback - 1.
        5. For current cluster, also evaluate projected value at:
        max(extrapolated_end, lookback - 1 + project_future).

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - k_clusters (int): Controls the k clusters calculation. Default is 4.
    - lookback (int): Controls the lookback calculation. Default is 250.
    - max_iterations (int): Controls the max iterations calculation. Default is 50.
    - polynomial_degree (int): Controls the polynomial degree calculation. Default is 2.
    - extend_to_current (bool): Controls the extend to current calculation. Default is True.
    - project_future (int): Controls the project future calculation. Default is 0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``prc_current_cluster_rank_4_250_50_2_1_0``, ``prc_current_cluster_centroid_4_250_50_2_1_0``, ``prc_current_cluster_fit_4_250_50_2_1_0``, ``prc_current_cluster_projection_4_250_50_2_1_0``, ``prc_centroid_1_4_250_50_2_1_0``, ``prc_fit_1_4_250_50_2_1_0``, ``prc_centroid_2_4_250_50_2_1_0``, ``prc_fit_2_4_250_50_2_1_0``, ``prc_centroid_3_4_250_50_2_1_0``, ``prc_fit_3_4_250_50_2_1_0``, ``prc_centroid_4_4_250_50_2_1_0``, ``prc_fit_4_4_250_50_2_1_0``.

Column meaning + practical usage:
    prc_current_cluster_rank_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.
    prc_current_cluster_centroid_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.
    prc_current_cluster_fit_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.
    prc_current_cluster_projection_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.
    prc_centroid_1_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.
    prc_fit_1_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.
    prc_centroid_2_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.
    prc_fit_2_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.
    prc_centroid_3_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.
    prc_fit_3_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.
    prc_centroid_4_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.
    prc_fit_4_4_250_50_2_1_0:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['prc_current_cluster_rank_4_250_50_2_1_0', 'prc_current_cluster_centroid_4_250_50_2_1_0', 'prc_current_cluster_fit_4_250_50_2_1_0', 'prc_current_cluster_projection_4_250_50_2_1_0', 'prc_centroid_1_4_250_50_2_1_0', 'prc_fit_1_4_250_50_2_1_0', 'prc_centroid_2_4_250_50_2_1_0', 'prc_fit_2_4_250_50_2_1_0', 'prc_centroid_3_4_250_50_2_1_0', 'prc_fit_3_4_250_50_2_1_0', 'prc_centroid_4_4_250_50_2_1_0', 'prc_fit_4_4_250_50_2_1_0']
    df[columns] = bta.polynomial_regression_clustering(df['high'], df['low'])

    # Method 2: Named result and individual column access
    result = bta.polynomial_regression_clustering(df['high'], df['low'])
    df['custom_prc_current_cluster_rank_4_250_50_2_1_0'] = result['prc_current_cluster_rank_4_250_50_2_1_0']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.polynomial_regression_clustering(df['high'], df['low']).add_prefix('polynomial_regression_clustering_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.polynomial_regression_clustering()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'prc_current_cluster_rank_4_250_50_2_1_0']].dropna()

More info:
    - Pine logic from: interesting_pinescripts/polinomial_regression_clustering.pine
"""

def test():
    """Run the generic indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["polynomial_regression_clustering"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
