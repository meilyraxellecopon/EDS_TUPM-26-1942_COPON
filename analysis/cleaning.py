"""Stage 3 (Filter) and Stage 4 (Clean)."""
import pandas as pd

from .errors import EmptySubsetError

# Rules that make a record physically impossible -> removed.
REMOVE_RULES = {
    "T2M_MAX below T2M_MIN": lambda d: d["T2M_MAX"] < d["T2M_MIN"],
    "RH2M outside 0-100 %": lambda d: (d["RH2M"] < 0) | (d["RH2M"] > 100),
    "WS2M negative": lambda d: d["WS2M"] < 0,
    "Solar radiation negative": lambda d: d["ALLSKY_SFC_SW_DWN"] < 0,
    "Precipitation negative": lambda d: d["PRECTOTCORR"] < 0,
    "Surface pressure outside 80-110 kPa": lambda d: (d["PS"] < 80) | (d["PS"] > 110),
}
# Rules that are only flagged (kept, reported, left for the analyst to judge).
FLAG_RULES = {
    "Dew point above air temperature by > 0.5 °C": lambda d: d["T2MDEW"] > d["T2M"] + 0.5,
}


def apply_filter(df, flt):
    """Keep records with start <= date <= end. Raises EmptySubsetError if none remain."""
    start, end = pd.Timestamp(flt["start"]), pd.Timestamp(flt["end"])
    out = df[(df["date"] >= start) & (df["date"] <= end)].copy()
    if out.empty:
        raise EmptySubsetError(
            f"The filter {flt['start']} to {flt['end']} retained no rows. Check config.FILTER.")
    return out.reset_index(drop=True)


def clean(df, required_inputs):
    """Remove duplicates, drop incomplete rows (no imputation), remove impossible values.

    Returns (clean_df, summary). Row counts at every step are recorded.
    """
    summary = {"rows_in": int(len(df))}

    dup_date = df.duplicated(subset=["YEAR", "DOY"], keep="first")
    summary["duplicate_dates_removed"] = int(dup_date.sum())
    df = df.loc[~dup_date]
    summary["rows_after_duplicates"] = int(len(df))

    summary["missing_by_column"] = {c: int(df[c].isna().sum()) for c in required_inputs}
    incomplete = df[required_inputs].isna().any(axis=1)
    summary["incomplete_rows_removed"] = int(incomplete.sum())
    df = df.loc[~incomplete]
    summary["rows_after_missing"] = int(len(df))

    removed = {}
    bad = pd.Series(False, index=df.index)
    for name, rule in REMOVE_RULES.items():
        hit = rule(df)
        removed[name] = int(hit.sum())
        bad |= hit
    summary["invalid_removed_by_rule"] = removed
    summary["invalid_rows_removed"] = int(bad.sum())
    df = df.loc[~bad]

    summary["flagged_not_removed"] = {n: int(r(df).sum()) for n, r in FLAG_RULES.items()}
    summary["rows_final"] = int(len(df))
    if df.empty:
        raise EmptySubsetError("No valid rows remain after cleaning.")
    return df.reset_index(drop=True), summary
