# ET₀ Field Monitor — AGR-01 Evapotranspiration Rates
**Course:** Computer Programming 1 Final Project (TUP Manila) · **Topic ID:** AGR-01 (Pillar 2 Smart Agriculture, Concept 01)
**Title:** **Estimating and Comparing Dry- and Wet-Season Reference Evapotranspiration in Science City of Muñoz, Nueva Ecija, Philippines, Using NASA POWER Daily Weather Data and the FAO-56 Penman-Monteith Method in a Flask Analytics Application (2020–2025)**

## Dataset
- **Source:** NASA POWER daily point data (MERRA-2 / CERES SYN1deg), https://power.larc.nasa.gov/data-access-viewer/
- **License:** openly available NASA data; cite NASA POWER when used.
- **Variables:** T2M, T2M_MAX, T2M_MIN, T2MDEW (°C), RH2M (%), WS2M (m/s), ALLSKY_SFC_SW_DWN (MJ/m²/day), PRECTOTCORR (mm/day), PS (kPa). Missing = -999.
- **Unique filter:** complete years 2021-01-01 to 2025-12-31 (edit `FILTER` in `config.py` to match what your instructor approved).
- **Groups:** Dry season (Nov-Apr) vs Wet season (May-Oct).
- **ET₀ is derived** (FAO-56 Penman-Monteith); the dataset contains no measured evapotranspiration.

## Retained from Activity 10 / new features
Retained: Flask, Jinja2, Flask-WTF, Flask-SQLAlchemy (SQLite), Flask-Login, `app.py`/`models.py`/`forms.py`, shared `base.html`, protected-page pattern.
New: password confirmation + duplicate-email check, logout via POST + CSRF, animated Sign In/Sign Up/Sign Out, `analysis/` pipeline package, dashboard, data view, methodology page, protected output routes, error pages, secret key from environment.

## Setup in Visual Studio Code (Windows)
1. Unzip, then in VS Code use **File > Open Folder** and pick the folder that contains `app.py` (open it directly, not its parent).
2. Open a terminal (**Terminal > New Terminal**) and run:
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   python app.py
   ```
   If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process Bypass` first. Press **Ctrl+Shift+P > Python: Select Interpreter** and choose the `venv` one.
3. Open http://127.0.0.1:5055. (Or press **F5** to launch with the included `.vscode/launch.json`.)

On first launch the app creates `.env` (random SECRET_KEY, git-ignored) and an empty `instance/app.db` automatically. The terminal prints `DEBUG:` lines showing the templates folder and whether `style.css` was found; if you ever see the old plain pages, check that these paths point to THIS folder and hard-refresh the browser (Ctrl+F5).

## Using the app
1. **Sign up** at `/register` (valid email, password ≥ 8 chars, matching confirmation).
2. **Sign in** at `/login` → you land on the protected dashboard.
3. **Regenerate analysis:** press **Run analysis** on the dashboard (or run `python -c "from analysis import run_pipeline; run_pipeline()"`). Cached results are in `outputs/tables/results.json` and name the source file and filter.
4. **Visualizations:** 4 static PNG graphs; 2 animations in iframes with Play/Pause/step/speed controls (Matplotlib `to_jshtml`, self-contained HTML in `outputs/animations/`).
5. **Sign out** with the nav button (POST + CSRF) → animated confirmation page with a link back to Sign In.

## Project layout
`app.py` routes · `config.py` settings/filter · `analysis/` loader, cleaning, et0, stats, interpret, visuals, pipeline · `templates/` · `static/` (public CSS/logo only) · `data/raw`, `data/processed` · `outputs/static|animations|tables` (served only through login-protected routes).

## Known limitations
ET₀ is a derived reference estimate from gridded reanalysis data; correlations with its own inputs are partly structural; season labels are a calendar assumption; no predictive model is trained; reported timings are single-machine wall-clock.
