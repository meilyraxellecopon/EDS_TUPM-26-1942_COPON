"""Stage 5 (Analyze): NumPy statistics. All functions take 1-D arrays of valid values."""
import numpy as np
import pandas as pd

from .errors import InsufficientDataError


def _arr(x, min_n=2, name="variable"):
    a = np.asarray(x, dtype=float)
    a = a[~np.isnan(a)]
    if a.size < min_n:
        raise InsufficientDataError(f"{name}: need at least {min_n} valid values, got {a.size}.")
    return a


def describe(x, ddof=1, name="variable", iqr_k=1.5):
    """Count, mean, median, std, variance, skewness, range, IQR and IQR-rule outliers."""
    a = _arr(x, 3, name)
    mean = float(np.mean(a))
    std = float(np.std(a, ddof=ddof))
    q1, med, q3 = (float(v) for v in np.percentile(a, [25, 50, 75]))
    iqr = q3 - q1
    lo, hi = q1 - iqr_k * iqr, q3 + iqr_k * iqr
    m2 = np.mean((a - mean) ** 2)
    # Fisher-Pearson moment coefficient g1 = m3 / m2^(3/2); undefined for constant data
    skew = float(np.mean((a - mean) ** 3) / m2 ** 1.5) if m2 > 0 else None
    return {
        "count": int(a.size), "mean": mean, "median": med, "std": std,
        "variance": float(np.var(a, ddof=ddof)), "min": float(a.min()), "max": float(a.max()),
        "range": float(a.max() - a.min()), "q1": q1, "q3": q3, "iqr": float(iqr),
        "skewness": skew, "fence_low": float(lo), "fence_high": float(hi),
        "outliers_low": int((a < lo).sum()), "outliers_high": int((a > hi).sum()),
        "outliers_total": int(((a < lo) | (a > hi)).sum()),
    }


def iqr_outlier_mask(x, k=1.5):
    a = np.asarray(x, dtype=float)
    q1, q3 = np.percentile(a, [25, 75])
    iqr = q3 - q1
    return (a < q1 - k * iqr) | (a > q3 + k * iqr)


def pearson(x, y):
    """Pearson r; returns None when either variable is constant."""
    a, b = np.asarray(x, float), np.asarray(y, float)
    if a.size < 3 or np.std(a) == 0 or np.std(b) == 0:
        return None
    return float(np.corrcoef(a, b)[0, 1])


def spearman(x, y):
    """Spearman rho = Pearson r of average ranks."""
    return pearson(pd.Series(x).rank().to_numpy(), pd.Series(y).rank().to_numpy())


def correlation_table(df, target, cols):
    rows = []
    for c in cols:
        if c == target:
            continue
        rows.append({"variable": c, "pearson_r": pearson(df[target], df[c]),
                     "spearman_rho": spearman(df[target], df[c])})
    return rows


def compare_groups(a, b, ddof=1):
    """Group statistics plus Welch t statistic and Cohen's d (no p-value computed)."""
    a, b = _arr(a, 2, "group A"), _arr(b, 2, "group B")
    ma, mb = a.mean(), b.mean()
    va, vb = a.var(ddof=ddof), b.var(ddof=ddof)
    se = np.sqrt(va / a.size + vb / b.size)
    pooled = np.sqrt(((a.size - 1) * va + (b.size - 1) * vb) / (a.size + b.size - 2))
    return {
        "mean_difference": float(ma - mb),
        "welch_t": float((ma - mb) / se) if se > 0 else None,
        "cohens_d": float((ma - mb) / pooled) if pooled > 0 else None,
    }
