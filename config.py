"""Central configuration: paths, approved dataset, unique filter, and secrets."""
import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _load_dotenv(path=BASE_DIR / ".env"):
    """Tiny .env reader so no extra dependency is needed."""
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))




def _ensure_env_file(path=BASE_DIR / ".env"):
    """First run: create a git-ignored .env holding a random SECRET_KEY (never in source)."""
    if not path.exists():
        path.write_text("SECRET_KEY=" + secrets.token_hex(32) + "\n", encoding="utf-8")


_ensure_env_file()
_load_dotenv()

# ---- Project identity -------------------------------------------------------
TOPIC_ID = "AGR-01"
PROJECT_TITLE = "Daily Reference Evapotranspiration (FAO-56) at 15.71°N, 120.90°E"
PILLAR = "Pillar 2: Smart Agriculture"
CONCEPT = "Evapotranspiration Rates"

# ---- Flask ------------------------------------------------------------------
# The secret key is NEVER stored in source. Set SECRET_KEY in .env or the shell.
# If it is missing, a random key is generated for this run only (sessions
# will reset on restart) and a warning is printed.
SECRET_KEY = os.environ.get("SECRET_KEY")
SECRET_KEY_IS_TEMPORARY = SECRET_KEY is None
if SECRET_KEY is None:
    SECRET_KEY = secrets.token_hex(32)

INSTANCE_DIR = BASE_DIR / "instance"
DATABASE_URI = "sqlite:///" + (INSTANCE_DIR / "app.db").as_posix()

# ---- Dataset ----------------------------------------------------------------
RAW_CSV = BASE_DIR / "data" / "raw" / "POWER_Point_Daily_20200101_20251231_015d71N_120d90E_LST.csv"
CLEAN_CSV = BASE_DIR / "data" / "processed" / "cleaned_et0.csv"
OUT_STATIC = BASE_DIR / "outputs" / "static"
OUT_ANIM = BASE_DIR / "outputs" / "animations"
OUT_TABLES = BASE_DIR / "outputs" / "tables"

DATASET = {
    "name": "NASA POWER Daily Point Data (MERRA-2 / CERES SYN1deg)",
    "url": "https://power.larc.nasa.gov/data-access-viewer/",
    "license": "NASA POWER data are openly available; cite NASA POWER Project (LaRC) when used.",
    "latitude": 15.71,
    "longitude": 120.90,
    "time_standard": "LST",
}

REQUIRED_COLUMNS = ["YEAR", "DOY", "T2M", "T2M_MAX", "T2M_MIN", "T2MDEW",
                    "RH2M", "WS2M", "ALLSKY_SFC_SW_DWN", "PRECTOTCORR", "PS"]
MISSING_SENTINEL = -999.0

# ---- Approved unique filter (EDIT to match what your instructor approved) ----
FILTER = {
    "start": "2021-01-01",   # first complete year after the 2020 start-up year
    "end": "2025-12-31",
    "description": "Complete years 2021-2025 (inclusive), daily records only.",
}

# ---- Comparison groups ------------------------------------------------------
# Philippine Type I climate: dry Nov-Apr, wet May-Oct (documented assumption).
DRY_MONTHS = (11, 12, 1, 2, 3, 4)
GROUP_LABELS = ("Dry season (Nov-Apr)", "Wet season (May-Oct)")

# ---- Statistics conventions -------------------------------------------------
DDOF = 1                      # sample variance / std (observed days = sample of climate)
IQR_K = 1.5                   # Tukey fence multiplier
STATS_VARIABLES = {           # column -> (label, unit)
    "ET0": ("Reference evapotranspiration ET0", "mm/day"),
    "ALLSKY_SFC_SW_DWN": ("Incoming shortwave radiation Rs", "MJ/m²/day"),
    "T2M": ("Mean air temperature", "°C"),
    "RH2M": ("Relative humidity", "%"),
    "WS2M": ("Wind speed at 2 m", "m/s"),
    "VPD": ("Vapour pressure deficit (es-ea)", "kPa"),
}
