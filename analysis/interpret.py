"""Builds engineering interpretations from the computed numbers (nothing hard-coded)."""


def _f(v, n=2):
    return "n/a" if v is None else f"{v:.{n}f}"


def interpret(res):
    d = res["descriptive"]
    et, rs = d["ET0"], d["ALLSKY_SFC_SW_DWN"]
    out = {}

    gap = et["mean"] - et["median"]
    out["descriptive"] = (
        f"Over {et['count']} valid days the typical derived ET0 is {_f(et['median'])} mm/day "
        f"(mean {_f(et['mean'])}, SD {_f(et['std'])} mm/day, variance {_f(et['variance'])} (mm/day)²). "
        f"The mean is {abs(gap):.2f} mm/day {'above' if gap > 0 else 'below'} the median, "
        f"so {'a few high-demand days pull the average up' if gap > 0.02 else 'a few low-demand (cloudy/rainy) days pull the average down' if gap < -0.02 else 'the centre is stable'}. "
        f"Solar radiation averages {_f(rs['mean'])} MJ/m²/day.")

    sk = et["skewness"]
    shape = ("approximately symmetric" if sk is not None and abs(sk) < 0.5 else
             "left-skewed (long tail of low-ET0 days)" if sk is not None and sk < 0 else
             "right-skewed (long tail of high-ET0 days)")
    out["distribution"] = (
        f"ET0 skewness is {_f(sk)}, i.e. {shape}. The IQR is {_f(et['iqr'])} mm/day and the full range is "
        f"{_f(et['range'])} mm/day ({_f(et['min'])} to {_f(et['max'])}).")

    out["outliers"] = (
        f"The 1.5×IQR rule flags {et['outliers_total']} ET0 days ({et['outliers_low']} low, "
        f"{et['outliers_high']} high; fences {_f(et['fence_low'])} to {_f(et['fence_high'])} mm/day). "
        f"They are retained: low values are consistent with overcast or rainy days and high values with "
        f"clear, dry, windy days. A flag is not evidence of a sensor fault.")

    cor = res["correlation"]
    ranked = sorted([c for c in cor if c["pearson_r"] is not None], key=lambda c: -abs(c["pearson_r"]))
    if ranked:
        top = ranked[0]
        out["correlation"] = (
            f"ET0 is most strongly associated with {top['variable']} (Pearson r = {_f(top['pearson_r'])}, "
            f"Spearman ρ = {_f(top['spearman_rho'])}). ET0 is calculated from these same weather inputs, so "
            f"these coefficients describe how the FAO-56 formula responds to each input in this sample, "
            f"not an independent physical test. Correlation does not establish causation.")
    else:
        out["correlation"] = "No correlation could be computed (constant variables)."

    g = res["groups"]
    a, b = g["group_a"], g["group_b"]
    out["groups"] = (
        f"{a['label']} (n={a['count']}) has mean ET0 {_f(a['mean'])} mm/day versus {_f(b['mean'])} mm/day for "
        f"{b['label']} (n={b['count']}): a difference of {_f(g['test']['mean_difference'])} mm/day "
        f"(Cohen's d = {_f(g['test']['cohens_d'])}, Welch t = {_f(g['test']['welch_t'])}). "
        f"This describes the observed sample only; season labels are a calendar assumption.")
    return out
