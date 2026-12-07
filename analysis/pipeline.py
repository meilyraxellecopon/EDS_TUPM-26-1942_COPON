"""Orchestrates the 8 processing stages. No Flask code lives here."""
import json
import time
from datetime import datetime

import numpy as np

import config
from . import cleaning, et0, loader, stats, visuals
from .errors import PipelineError, InsufficientDataError
from .interpret import interpret

RESULTS_JSON = config.OUT_TABLES / "results.json"


def _clean_json(o):
    if isinstance(o, dict):
        return {k: _clean_json(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean_json(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, np.integer):
        return int(o)
    return o


def load_cached_results():
    """Return the last saved results dict, or None if the pipeline has not been run."""
    if RESULTS_JSON.is_file():
        try:
            return json.loads(RESULTS_JSON.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
    return None


def run_pipeline():
    """Run all stages and write outputs. Raises PipelineError subclasses for expected faults."""
    for d in (config.OUT_STATIC, config.OUT_ANIM, config.OUT_TABLES, config.CLEAN_CSV.parent):
        d.mkdir(parents=True, exist_ok=True)
    t_all = time.perf_counter()
    timing, trace = {}, []

    def stage(name, t0):
        timing[name] = round(time.perf_counter() - t0, 3)

    # 1 Load
    t0 = time.perf_counter()
    raw, meta = loader.load_raw(config.RAW_CSV, config.REQUIRED_COLUMNS)
    trace.append(("Raw records loaded", len(raw)))
    stage("1 Load", t0)
    lat = meta.get("latitude", config.DATASET["latitude"])
    elev = meta.get("elevation_m")
    if elev is None:
        raise PipelineError("Elevation could not be read from the CSV header; it is required for ET0.")

    # 2 Standardize
    t0 = time.perf_counter()
    numeric = [c for c in config.REQUIRED_COLUMNS]
    std_df, std_log = loader.standardize(raw, config.MISSING_SENTINEL, numeric)
    trace.append(("After standardize (valid dates)", len(std_df)))
    stage("2 Standardize", t0)

    # 3 Filter (applied after dates exist, before cleaning)
    t0 = time.perf_counter()
    filt = cleaning.apply_filter(std_df, config.FILTER)
    trace.append((f"After filter {config.FILTER['start']} to {config.FILTER['end']}", len(filt)))
    stage("3 Filter", t0)

    # 4 Clean
    t0 = time.perf_counter()
    inputs = [c for c in config.REQUIRED_COLUMNS if c not in ("YEAR", "DOY", "PRECTOTCORR")]
    clean_df, clean_sum = cleaning.clean(filt, inputs + ["PRECTOTCORR"])
    trace += [("After duplicate removal", clean_sum["rows_after_duplicates"]),
              ("After removing incomplete rows", clean_sum["rows_after_missing"]),
              ("Final analysed rows", clean_sum["rows_final"])]
    stage("4 Clean", t0)

    # 5 Analyze
    t0 = time.perf_counter()
    df = et0.add_et0(clean_df, lat, elev)
    bad_et = df["ET0"].isna() | (df["ET0"] < 0)
    n_bad_et = int(bad_et.sum())
    df = df.loc[~bad_et].reset_index(drop=True)
    if n_bad_et:
        trace.append(("After removing invalid ET0 (NaN/negative)", len(df)))
    df["group"] = np.where(df["month"].isin(config.DRY_MONTHS),
                           config.GROUP_LABELS[0], config.GROUP_LABELS[1])
    df["ET0_outlier_iqr"] = stats.iqr_outlier_mask(df["ET0"], config.IQR_K)

    cols = list(config.STATS_VARIABLES)
    descriptive = {c: stats.describe(df[c], config.DDOF, c, config.IQR_K) for c in cols}
    correlation = stats.correlation_table(df, "ET0", cols)
    ga = df.loc[df["group"] == config.GROUP_LABELS[0], "ET0"]
    gb = df.loc[df["group"] == config.GROUP_LABELS[1], "ET0"]
    if len(ga) < 2 or len(gb) < 2:
        raise InsufficientDataError("Each comparison group needs at least 2 valid days; adjust config.FILTER.")
    groups = {
        "group_a": {"label": config.GROUP_LABELS[0], **stats.describe(ga, config.DDOF, "dry", config.IQR_K)},
        "group_b": {"label": config.GROUP_LABELS[1], **stats.describe(gb, config.DDOF, "wet", config.IQR_K)},
        "test": stats.compare_groups(ga, gb, config.DDOF),
    }
    stage("5 Analyze", t0)

    res = {
        "meta": {
            "topic_id": config.TOPIC_ID, "title": config.PROJECT_TITLE,
            "dataset": config.DATASET, "source_file": meta["file"],
            "latitude": lat, "elevation_m": elev,
            "filter": config.FILTER, "groups": list(config.GROUP_LABELS),
            "dry_months": list(config.DRY_MONTHS),
            "ddof": config.DDOF, "iqr_k": config.IQR_K,
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "date_min": str(df["date"].min().date()), "date_max": str(df["date"].max().date()),
            "n_rows": int(len(df)),
        },
        "cleaning": {**clean_sum, "standardize": std_log, "invalid_et0_removed": n_bad_et, "trace": trace},
        "descriptive": descriptive, "correlation": correlation, "groups": groups,
        "variables": {k: list(v) for k, v in config.STATS_VARIABLES.items()},
    }
    res["interpretation"] = interpret(res)

    # 6 Visualize
    t0 = time.perf_counter()
    labels = [v[0].split(" (")[0] for v in config.STATS_VARIABLES.values()]
    short = ["ET0", "Rs", "T mean", "RH", "Wind", "VPD"]
    visuals.static_hist(df, res, config.OUT_STATIC / "fig1_et0_histogram.png")
    visuals.static_box(df, config.GROUP_LABELS, config.OUT_STATIC / "fig2_season_boxplot.png")
    visuals.static_heatmap(df, cols, short, config.OUT_STATIC / "fig3_correlation_heatmap.png")
    visuals.static_monthly(df, config.OUT_STATIC / "fig4_monthly_cycle.png")
    a1 = visuals.animation_timeseries(df, config.OUT_ANIM / "anim1_timeseries_reveal.html")
    a2 = visuals.animation_monthly_scatter(df, config.OUT_ANIM / "anim2_monthly_scatter.html")
    res["animations"] = {"anim1": a1, "anim2": a2}
    stage("6 Visualize", t0)

    # 8 Export (7 Present happens in Flask)
    t0 = time.perf_counter()
    df.to_csv(config.CLEAN_CSV, index=False)
    import pandas as pd
    pd.DataFrame(descriptive).T.to_csv(config.OUT_TABLES / "descriptive_stats.csv")
    pd.DataFrame(correlation).to_csv(config.OUT_TABLES / "correlation.csv", index=False)
    pd.DataFrame([groups["group_a"], groups["group_b"]]).to_csv(config.OUT_TABLES / "group_comparison.csv", index=False)
    pd.DataFrame(trace, columns=["step", "rows"]).to_csv(config.OUT_TABLES / "cleaning_summary.csv", index=False)
    stage("8 Export", t0)

    res["timing"] = {**timing, "total_s": round(time.perf_counter() - t_all, 3),
                     "scope": f"Stages 1-6 and 8 on {meta['raw_rows']} raw rows ({len(df)} analysed); "
                              "wall-clock on the machine that ran this analysis; excludes web rendering."}
    RESULTS_JSON.write_text(json.dumps(_clean_json(res), indent=2), encoding="utf-8")
    return _clean_json(res)
