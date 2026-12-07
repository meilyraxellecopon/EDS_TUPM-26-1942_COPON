"""Stage 1 (Load) and Stage 2 (Standardize)."""
import re
from pathlib import Path

import numpy as np
import pandas as pd

from .errors import DataFileError, MissingColumnError


def load_raw(path, required_columns):
    """Read a NASA POWER CSV (header block + table). Returns (df, metadata)."""
    path = Path(path)
    if not path.is_file():
        raise DataFileError(f"Dataset file not found: {path.name}. Place it in data/raw/.")
    try:
        text = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError as exc:
        raise DataFileError(f"Could not read {path.name}: {exc}") from exc

    header_idx = next((i for i, ln in enumerate(text) if ln.startswith("YEAR,")), None)
    if header_idx is None:
        raise MissingColumnError("Could not find the 'YEAR,DOY,...' table header in the CSV.")

    meta = {"file": path.name, "header_lines": header_idx}
    block = "\n".join(text[:header_idx])
    m = re.search(r"elevation.*?=\s*([\d.]+)\s*meters", block)
    meta["elevation_m"] = float(m.group(1)) if m else None
    m = re.search(r"latitude\s+([-\d.]+)\s+longitude\s+([-\d.]+)", block)
    if m:
        meta["latitude"], meta["longitude"] = float(m.group(1)), float(m.group(2))

    df = pd.read_csv(path, skiprows=header_idx)
    missing = [c for c in required_columns if c not in df.columns]
    if missing:
        raise MissingColumnError(f"Required column(s) missing from dataset: {', '.join(missing)}")
    meta["raw_rows"] = int(len(df))
    return df, meta


def standardize(df, sentinel, numeric_cols):
    """Convert types, map the -999 sentinel to NaN, build a date, record failures.

    Returns (df, log). The original frame is not modified.
    """
    out = df.copy()
    log = {"conversion_failures": {}, "sentinel_values": {}, "bad_dates": 0}
    for col in numeric_cols:
        converted = pd.to_numeric(out[col], errors="coerce")
        log["conversion_failures"][col] = int((converted.isna() & out[col].notna()).sum())
        is_sentinel = converted == sentinel
        log["sentinel_values"][col] = int(is_sentinel.sum())
        out[col] = converted.mask(is_sentinel, np.nan)

    year = out["YEAR"].astype("float")
    doy = out["DOY"].astype("float")
    base = pd.to_datetime(year.astype("Int64").astype("string") + "-01-01", errors="coerce")
    out["date"] = base + pd.to_timedelta(doy - 1, unit="D")
    # DOY must stay inside its year (e.g. DOY 366 in a non-leap year is invalid)
    bad = out["date"].isna() | (out["date"].dt.year != year)
    log["bad_dates"] = int(bad.sum())
    out = out.loc[~bad].reset_index(drop=True)
    out["YEAR"] = out["YEAR"].astype(int)
    out["DOY"] = out["DOY"].astype(int)
    out["month"] = out["date"].dt.month
    return out, log
