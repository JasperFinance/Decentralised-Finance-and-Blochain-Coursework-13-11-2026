"""Chronological backtest, sensitivity analysis and adverse scenario.

Usage
    python run_backtest.py                      # all data in data/raw
    python run_backtest.py --until 2026-10-23   # only origins up to this date
    python run_backtest.py --out outputs

Design (see README for the reasoning)
  * Forecast origins: every Friday 12:00 London, like the real cutoff.
  * Baseline: latest S&P 500 close published by the origin (normally Thursday).
  * Target: official close seven days later (the following Friday).
  * At every origin the regression is re-fitted using ONLY completed weeks whose
    target close was published before the origin (expanding window).
  * First scored origin needs 104 completed weeks of training (two years).
  * The last 52 scored origins are a hold-out, reported separately and never
    used to choose settings.
"""
import argparse
import sys
from dataclasses import replace
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent / "src"))
import sp500fc as S  # noqa: E402

HOLDOUT = 52
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, INK2, MUTED, GRID, AXIS, SURF = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"


def split_summary(bt):
    cut = bt["origin_date"].iloc[-HOLDOUT]
    parts = {"full": bt, "pre_holdout": bt[bt["origin_date"] < cut],
             "holdout_last52": bt[bt["origin_date"] >= cut]}
    out = []
    for name, p in parts.items():
        s = S.summarise(p)
        s.insert(0, "period", f"{name} ({p['origin_date'].min()} to {p['origin_date'].max()})")
        out.append(s)
    return pd.concat(out, ignore_index=True)


def sensitivity(ds, base_cfg, until):
    grid = []
    for k, vals in {"shrink": [0.0, 0.25, 0.5, 0.75, 1.0],
                    "mom_lookback": [5, 10, 20, 60],
                    "rate_lookback": [20, 40, 60, 120],
                    "window": [None, 156, 260]}.items():
        for v in vals:
            cfg = replace(base_cfg, **{k: v})
            bt = S.backtest(ds, cfg)
            bt = bt[bt["origin_date"] <= until]
            s = S.summarise(bt, models=["unchanged", "drift", S.PRIMARY_MODEL]).set_index("model")
            grid.append({"parameter": k, "value": "expanding" if v is None else v,
                         "is_base_setting": getattr(base_cfg, k) == v,
                         "n": len(bt),
                         "primary_mean_abs_pct_err": s.loc[S.PRIMARY_MODEL, "mean_abs_pct_err"],
                         "primary_mean_marks": s.loc[S.PRIMARY_MODEL, "mean_marks"],
                         "drift_mean_marks": s.loc["drift", "mean_marks"],
                         "unchanged_mean_marks": s.loc["unchanged", "mean_marks"]})
    return pd.DataFrame(grid)


def style(ax):
    ax.set_facecolor(SURF)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(AXIS)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def charts(bt, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = pd.to_datetime(bt["origin_date"])

    # 1. Cumulative accuracy-mark gain over the unchanged benchmark
    fig, ax = plt.subplots(figsize=(8, 4), dpi=150, facecolor=SURF)
    style(ax)
    for m, c, lab in [(S.PRIMARY_MODEL, BLUE, "Momentum + 2y yield (primary)"), ("drift", ORANGE, "Drift only")]:
        y = (bt[f"marks_{m}"] - bt["marks_unchanged"]).cumsum()
        ax.plot(d, y, color=c, linewidth=2, label=lab)
    ax.axhline(0, color=AXIS, linewidth=1)
    ax.axvline(d.iloc[-HOLDOUT], color=MUTED, linewidth=1, linestyle=(0, (3, 3)))
    ax.text(d.iloc[-HOLDOUT], ax.get_ylim()[1], " hold-out", color=MUTED, fontsize=8, va="top")
    ax.set_title("Cumulative accuracy marks gained vs unchanged-price benchmark", color=INK, fontsize=11, loc="left")
    ax.set_ylabel("marks (sum over weekly origins)", color=INK2, fontsize=9)
    ax.legend(frameon=False, fontsize=8, labelcolor=INK2, loc="upper left")
    fig.tight_layout(); fig.savefig(out / "fig1_cumulative_marks_vs_benchmark.png"); plt.close(fig)

    # 2. Coefficient paths (re-fitted at every origin)
    fig, axes = plt.subplots(1, 2, figsize=(8, 3.2), dpi=150, facecolor=SURF)
    for ax, k, lab in [(axes[0], "mom", "Momentum slope (after shrinkage)"),
                       (axes[1], "dy2", "2y yield-change slope (after shrinkage)")]:
        style(ax)
        ax.plot(d, bt[f"b_{S.PRIMARY_MODEL}_{k}"], color=BLUE, linewidth=2)
        ax.axhline(0, color=AXIS, linewidth=1)
        ax.set_title(lab, color=INK, fontsize=10, loc="left")
    fig.tight_layout(); fig.savefig(out / "fig2_coefficient_paths.png"); plt.close(fig)

    # 3. Weekly absolute % error, primary vs benchmark (hold-out period)
    h = bt.tail(HOLDOUT)
    fig, ax = plt.subplots(figsize=(8, 3.4), dpi=150, facecolor=SURF)
    style(ax)
    hd = pd.to_datetime(h["origin_date"])
    ax.plot(hd, h["E_unchanged"], color=ORANGE, linewidth=2, marker="o", markersize=3, label="Unchanged price")
    ax.plot(hd, h[f"E_{S.PRIMARY_MODEL}"], color=BLUE, linewidth=2, marker="o", markersize=3, label="Primary model")
    ax.set_title("Hold-out: weekly absolute % error (5 % = 25 marks lost)", color=INK, fontsize=11, loc="left")
    ax.set_ylabel("absolute % error", color=INK2, fontsize=9)
    ax.legend(frameon=False, fontsize=8, labelcolor=INK2)
    fig.tight_layout(); fig.savefig(out / "fig3_holdout_errors.png"); plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--until", default=None, help="last origin date to score (YYYY-MM-DD)")
    ap.add_argument("--out", default="outputs")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)

    cfg = S.Config()
    ds = S.Dataset.load()
    until = date.fromisoformat(a.until) if a.until else date.max
    bt = S.backtest(ds, cfg)
    bt = bt[bt["origin_date"] <= until].reset_index(drop=True)
    bt.to_csv(out / "backtest_weekly.csv", index=False)

    summ = split_summary(bt)
    summ.to_csv(out / "backtest_summary.csv", index=False)

    sens = sensitivity(ds, cfg, until)
    sens.to_csv(out / "sensitivity.csv", index=False)

    # Failures: the ten worst weeks for the primary model
    worst = bt.nlargest(10, f"E_{S.PRIMARY_MODEL}")[
        ["origin_date", "target_date", "baseline", "actual", "ret", f"F_{S.PRIMARY_MODEL}",
         f"E_{S.PRIMARY_MODEL}", f"marks_{S.PRIMARY_MODEL}", "E_unchanged"]]
    worst.to_csv(out / "worst_weeks.csv", index=False)

    # Empirical forecast-error quantiles -> 80% / 90% prediction interval (returns)
    resid = bt["ret"] - (bt[f"F_{S.PRIMARY_MODEL}"] / bt["baseline"] - 1)
    q = resid.quantile([0.05, 0.10, 0.50, 0.90, 0.95]).to_dict()

    # Adverse scenarios: what the score would be if they happened
    weekly = bt["ret"]
    adverse = {
        "historical_5th_pct_weekly_return": float(weekly.quantile(0.05)),
        "historical_1st_pct_weekly_return": float(weekly.quantile(0.01)),
        "worst_weekly_return_in_sample": float(weekly.min()),
    }
    # Marks lost if the latest forecast return met a historically bad week
    r_f = float((bt[f"F_{S.PRIMARY_MODEL}"] / bt["baseline"] - 1).iloc[-1])
    for key, r_a in [("5th", adverse["historical_5th_pct_weekly_return"]),
                     ("1st", adverse["historical_1st_pct_weekly_return"])]:
        e, m = S.accuracy_marks(1 + r_f, 1 + r_a)
        adverse[f"marks_if_{key}_pct_week_vs_primary_forecast"] = m
    S.save_json({"forecast_error_quantiles_return": q, "adverse": adverse,
                 "config": cfg.__dict__, "n_scored_origins": len(bt),
                 "first_origin": str(bt["origin_date"].min()), "last_origin": str(bt["origin_date"].max())},
                out / "risk_and_intervals.json")

    charts(bt, out)

    pd.set_option("display.width", 200)
    print(summ[["period", "model", "n", "mean_abs_pct_err", "mean_marks", "worst_marks",
                "beats_unchanged_share", "t_stat_vs_unchanged"]].round(4).to_string(index=False))
    print("\nSensitivity (primary model mean marks):")
    print(sens.round(3).to_string(index=False))
    print("\nForecast-error quantiles (return):", {k: round(v, 4) for k, v in q.items()})
    print("Adverse:", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in adverse.items()})
    print(f"\nSaved to {out}/")


if __name__ == "__main__":
    main()
