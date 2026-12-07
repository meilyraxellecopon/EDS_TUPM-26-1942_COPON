"""FAO-56 Penman-Monteith reference evapotranspiration (derived estimate).

ET0 = [0.408*D*(Rn-G) + g*(900/(T+273))*u2*(es-ea)] / [D + g*(1+0.34*u2)]
Allen et al. (1998), FAO Irrigation and Drainage Paper 56.
"""
import numpy as np

GSC = 0.0820          # solar constant, MJ/m²/min
SIGMA = 4.903e-9      # Stefan-Boltzmann, MJ/K⁴/m²/day
ALBEDO = 0.23         # grass reference crop


def svp(t):
    """Saturation vapour pressure e°(T) in kPa (T in °C). FAO-56 Eq. 11."""
    return 0.6108 * np.exp(17.27 * t / (t + 237.3))


def svp_slope(t):
    """Slope of the saturation vapour pressure curve (kPa/°C). FAO-56 Eq. 13."""
    return 4098.0 * svp(t) / (t + 237.3) ** 2


def extraterrestrial_radiation(doy, lat_deg):
    """Ra in MJ/m²/day. FAO-56 Eq. 21."""
    phi = np.radians(lat_deg)
    doy = np.asarray(doy, dtype=float)
    dr = 1 + 0.033 * np.cos(2 * np.pi * doy / 365)
    delta = 0.409 * np.sin(2 * np.pi * doy / 365 - 1.39)
    ws = np.arccos(np.clip(-np.tan(phi) * np.tan(delta), -1, 1))
    return (24 * 60 / np.pi) * GSC * dr * (
        ws * np.sin(phi) * np.sin(delta) + np.cos(phi) * np.cos(delta) * np.sin(ws))


def add_et0(df, lat_deg, elevation_m):
    """Return a copy of df with Ra, Rso, Rn, es, ea, VPD and ET0 columns added."""
    out = df.copy()
    t = out["T2M"].to_numpy(float)
    tmax = out["T2M_MAX"].to_numpy(float)
    tmin = out["T2M_MIN"].to_numpy(float)
    tdew = out["T2MDEW"].to_numpy(float)
    rs = out["ALLSKY_SFC_SW_DWN"].to_numpy(float)
    u2 = out["WS2M"].to_numpy(float)
    p = out["PS"].to_numpy(float)

    es = (svp(tmax) + svp(tmin)) / 2.0
    ea = svp(tdew)
    delta = svp_slope(t)
    gamma = 0.000665 * p
    ra = extraterrestrial_radiation(out["DOY"].to_numpy(), lat_deg)
    rso = (0.75 + 2e-5 * elevation_m) * ra
    rs_rso = np.clip(rs / rso, 0.0, 1.0)
    rns = (1 - ALBEDO) * rs
    rnl = SIGMA * (((tmax + 273.16) ** 4 + (tmin + 273.16) ** 4) / 2.0) \
        * (0.34 - 0.14 * np.sqrt(ea)) * (1.35 * rs_rso - 0.35)
    rn = rns - rnl                      # G assumed 0 for daily steps
    et0 = (0.408 * delta * rn + gamma * 900.0 / (t + 273.0) * u2 * (es - ea)) \
        / (delta + gamma * (1 + 0.34 * u2))

    out["Ra"], out["Rso"], out["Rn"] = ra, rso, rn
    out["es"], out["ea"], out["VPD"] = es, ea, es - ea
    out["ET0"] = et0
    return out
