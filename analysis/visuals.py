"""Stage 6 (Visualize): 4 static PNGs and 2 Matplotlib animations (HTML with controls)."""
import calendar

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.animation import FuncAnimation

plt.rcParams["animation.embed_limit"] = 80  # MB
GREEN, SKY, SUN, EARTH = "#2f7d4f", "#2b7a9b", "#e0a526", "#8a5a34"


def _style(ax):
    ax.grid(alpha=0.25)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def static_hist(df, res, path):
    et = df["ET0"].to_numpy()
    fig, ax = plt.subplots(figsize=(7, 4), dpi=130)
    ax.hist(et, bins=30, color=GREEN, alpha=0.85, edgecolor="white")
    d = res["descriptive"]["ET0"]
    ax.axvline(d["mean"], color=SUN, lw=2, label=f"Mean {d['mean']:.2f}")
    ax.axvline(d["median"], color=SKY, lw=2, ls="--", label=f"Median {d['median']:.2f}")
    ax.set(title=f"Distribution of daily ET0 (n={d['count']})",
           xlabel="ET0 (mm/day)", ylabel="Number of days")
    ax.legend(); _style(ax); fig.tight_layout(); fig.savefig(path); plt.close(fig)


def static_box(df, labels, path):
    a = df.loc[df["group"] == labels[0], "ET0"]
    b = df.loc[df["group"] == labels[1], "ET0"]
    fig, ax = plt.subplots(figsize=(6, 4), dpi=130)
    bp = ax.boxplot([a, b], tick_labels=[f"{labels[0]}\n(n={len(a)})", f"{labels[1]}\n(n={len(b)})"],
                    patch_artist=True, widths=0.5)
    for patch, c in zip(bp["boxes"], (SUN, SKY)):
        patch.set_facecolor(c); patch.set_alpha(0.7)
    ax.set(title="Daily ET0 by season", ylabel="ET0 (mm/day)")
    _style(ax); fig.tight_layout(); fig.savefig(path); plt.close(fig)


def static_heatmap(df, cols, labels, path):
    corr = df[cols].corr(method="pearson").to_numpy()
    fig, ax = plt.subplots(figsize=(6.4, 5.2), dpi=130)
    im = ax.imshow(corr, cmap="RdYlGn", vmin=-1, vmax=1)
    ax.set_xticks(range(len(cols)), labels, rotation=40, ha="right")
    ax.set_yticks(range(len(cols)), labels)
    for i in range(len(cols)):
        for j in range(len(cols)):
            ax.text(j, i, f"{corr[i, j]:.2f}", ha="center", va="center", fontsize=8)
    fig.colorbar(im, ax=ax, label="Pearson r")
    ax.set_title("Correlation of ET0 and weather inputs")
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def static_monthly(df, path):
    g = df.groupby("month")["ET0"]
    mean, q1, q3 = g.mean(), g.quantile(0.25), g.quantile(0.75)
    fig, ax = plt.subplots(figsize=(7, 4), dpi=130)
    ax.fill_between(mean.index, q1, q3, color=GREEN, alpha=0.25, label="Interquartile range")
    ax.plot(mean.index, mean, color=GREEN, marker="o", label="Monthly mean")
    ax.set_xticks(range(1, 13), [calendar.month_abbr[m] for m in range(1, 13)])
    ax.set(title="Seasonal cycle of ET0 (all years pooled)", xlabel="Month", ylabel="ET0 (mm/day)")
    ax.legend(); _style(ax); fig.tight_layout(); fig.savefig(path); plt.close(fig)


def _write_anim(anim, fig, path, title, fps):
    html = anim.to_jshtml(fps=fps, default_mode="loop")
    plt.close(fig)
    page = (f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{title}</title>"
            "<style>body{font-family:sans-serif;margin:8px;background:#fff}</style></head>"
            f"<body>{html}</body></html>")
    path.write_text(page, encoding="utf-8")


def animation_timeseries(df, path, step=21):
    """Frame variable: cumulative number of observed days (one frame per `step` days)."""
    dates, y = df["date"].to_numpy(), df["ET0"].to_numpy()
    roll = pd.Series(y).rolling(7, min_periods=1).mean().to_numpy()
    idx = list(range(step, len(df), step)) + [len(df)]
    fig, ax = plt.subplots(figsize=(8, 3.8), dpi=65)
    ax.set_xlim(dates[0], dates[-1]); ax.set_ylim(0, float(np.nanmax(y)) * 1.1)
    ax.set(ylabel="ET0 (mm/day)", xlabel="Date (LST)")
    (l1,) = ax.plot([], [], color=GREEN, lw=0.6, alpha=0.6, label="Daily ET0")
    (l2,) = ax.plot([], [], color=SUN, lw=1.8, label="7-day mean")
    ax.legend(loc="upper right", fontsize=8); _style(ax)
    ttl = ax.set_title("")

    def update(i):
        n = idx[i]
        l1.set_data(dates[:n], y[:n]); l2.set_data(dates[:n], roll[:n])
        ttl.set_text(f"Cumulative reveal: days 1-{n} of {len(df)}  (to {str(dates[n-1])[:10]})")
        return l1, l2, ttl

    anim = FuncAnimation(fig, update, frames=len(idx), blit=False)
    fig.tight_layout()
    _write_anim(anim, fig, path, "ET0 time-series reveal", fps=6)
    return {"frames": len(idx), "frame_variable": f"cumulative observed days (step {step} d)"}


def animation_monthly_scatter(df, path):
    """Frame variable: calendar month (all years pooled). Axes fixed across frames."""
    rs, et = df["ALLSKY_SFC_SW_DWN"].to_numpy(), df["ET0"].to_numpy()
    fig, ax = plt.subplots(figsize=(6.5, 4.4), dpi=70)
    ax.scatter(rs, et, s=5, color="#bbbbbb", label="All other months")
    ax.set_xlim(rs.min() - 0.5, rs.max() + 0.5); ax.set_ylim(0, et.max() * 1.1)
    ax.set(xlabel="Solar radiation Rs (MJ/m²/day)", ylabel="ET0 (mm/day)")
    sc = ax.scatter([], [], s=12, color=SUN, label="Selected month")
    ax.legend(loc="lower right", fontsize=8); _style(ax)
    ttl = ax.set_title("")

    def update(m):
        sub = df[df["month"] == m + 1]
        sc.set_offsets(np.c_[sub["ALLSKY_SFC_SW_DWN"], sub["ET0"]])
        r = np.corrcoef(sub["ALLSKY_SFC_SW_DWN"], sub["ET0"])[0, 1] if len(sub) > 2 else float("nan")
        ttl.set_text(f"{calendar.month_name[m + 1]}: n={len(sub)}, mean ET0={sub['ET0'].mean():.2f} mm/day, r={r:.2f}")
        return sc, ttl

    anim = FuncAnimation(fig, update, frames=12, blit=False)
    fig.tight_layout()
    _write_anim(anim, fig, path, "ET0 vs radiation by month", fps=1.5)
    return {"frames": 12, "frame_variable": "calendar month (Jan-Dec, all years pooled)"}
