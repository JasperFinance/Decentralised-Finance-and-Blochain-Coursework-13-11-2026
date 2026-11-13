"""S&P 500 one-week forecasting library.

Everything a forecast needs lives here: loading the frozen data, the
publication-time rules, factor construction, the regression, the
chronological backtest and the accuracy score from the brief.

Conventions
-----------
* Returns and factor values are decimals (0.01 = 1 per cent).
* Yield changes are in percentage points (0.10 = 10 basis points).
* All timestamps are timezone aware. Origins are Fridays at 12:00
  Europe/London, like the real information cutoff.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field, asdict
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

LONDON = ZoneInfo("Europe/London")
NEW_YORK = ZoneInfo("America/New_York")
UTC = ZoneInfo("UTC")

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

# --------------------------------------------------------------------------
# Publication-time assumptions (documented in README, section "Timing")
# --------------------------------------------------------------------------
# S&P 500 official close: the market closes 16:00 New York. S&P DJI end-of-day
# values are treated as usable from 18:00 New York the same day (a two-hour
# buffer after the close).
SPX_PUBLISH_NY = time(18, 0)
# DGS2 (FRED, from Federal Reserve H.15): FRED posts each day's value on the
# following business day, around 16:15 New York. We use 16:30 New York on the
# next weekday as the publication time. This is deliberately conservative: at
# Friday noon London the Thursday yield is NOT used, only Wednesday's.
DGS2_PUBLISH_NY = time(16, 30)
TARGET_CLOSE_NY = time(16, 0)


def accuracy_marks(forecast: float, actual: float) -> tuple[float, float]:
    """Brief formula: E = 100|F-A|/A, D = min(50, 0.5*E/0.1), score = 50-D."""
    if forecast <= 0 or actual <= 0:
        raise ValueError("Use positive index levels")
    e = 100.0 * abs(forecast - actual) / actual
    d = min(50.0, 0.5 * e / 0.1)
    return e, round(50.0 - d, 2)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


# --------------------------------------------------------------------------
# Data loading
# --------------------------------------------------------------------------
def load_spdji(path: Path = RAW / "SPDJI_SP500_PerformanceGraphExport.xls") -> pd.Series:
    """Official S&P 500 price-return index levels exported from S&P DJI."""
    x = pd.read_excel(path, header=None, usecols=[0, 1], names=["date", "close"], engine="calamine")
    d = pd.to_datetime(x["date"], errors="coerce", format="mixed")
    x = x[d.notna()].copy()
    x["date"] = pd.to_datetime(x["date"]).dt.date
    x["close"] = x["close"].astype(float)
    s = x.set_index("date")["close"].sort_index()
    if s.index.has_duplicates:
        raise ValueError("Duplicate dates in S&P DJI export")
    return s


def load_fred(path: Path, col: str) -> pd.Series:
    x = pd.read_csv(path)
    x[col] = pd.to_numeric(x[col], errors="coerce")  # FRED blanks = holidays
    x = x.dropna()
    x["observation_date"] = pd.to_datetime(x["observation_date"]).dt.date
    return x.set_index("observation_date")[col].sort_index()


def next_weekday(d: date) -> date:
    d = d + timedelta(days=1)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


@dataclass
class Dataset:
    spx: pd.Series            # official closes indexed by trading date
    spx_pub: pd.Series        # publication timestamp (UTC) of each close
    dgs2: pd.Series           # 2y yield, percent
    dgs2_pub: pd.Series       # publication timestamp (UTC)
    fred_spx: pd.Series | None = None

    @classmethod
    def load(cls) -> "Dataset":
        # Combine every S&P DJI export in data/raw (the 3 Nov ten-year file and
        # the 13 Nov one-year file). Overlapping days must agree to the cent.
        parts = [load_spdji(p) for p in sorted(RAW.glob("SPDJI_SP500_PerformanceGraphExport*.xls"))]
        spx = parts[0]
        for q in parts[1:]:
            common = spx.index.intersection(q.index)
            if len(common) and (spx.loc[common] - q.loc[common]).abs().max() > 0.005:
                raise ValueError("S&P DJI exports disagree on overlapping dates")
            spx = pd.concat([spx, q[~q.index.isin(spx.index)]]).sort_index()
        dgs2 = load_fred(RAW / "FRED_DGS2.csv", "DGS2")
        fred_spx = load_fred(RAW / "FRED_SP500.csv", "SP500")
        spx_pub = pd.Series(
            [datetime.combine(d, SPX_PUBLISH_NY, NEW_YORK).astimezone(UTC) for d in spx.index],
            index=spx.index)
        # Publication = the next date on which the bond market reported a
        # value (so US holidays push publication back), or the next weekday
        # for the newest observation.
        idx = list(dgs2.index)
        nxt = idx[1:] + [next_weekday(idx[-1])]
        dgs2_pub = pd.Series(
            [datetime.combine(n, DGS2_PUBLISH_NY, NEW_YORK).astimezone(UTC) for n in nxt],
            index=dgs2.index)
        return cls(spx, spx_pub, dgs2, dgs2_pub, fred_spx)

    # Information set at a cutoff: only observations published by then.
    def spx_at(self, cutoff: datetime) -> pd.Series:
        return self.spx[self.spx_pub <= cutoff]

    def dgs2_at(self, cutoff: datetime) -> pd.Series:
        return self.dgs2[self.dgs2_pub <= cutoff]

    def target_close(self, target_date: date) -> tuple[date, float] | None:
        """Official close on the target date, or the latest close before it
        if the market was shut (brief rule). None if not yet in the data."""
        if self.spx.index.max() < target_date:
            return None
        s = self.spx[self.spx.index <= target_date]
        # Must be in the same week as the target (guards against data gaps).
        if (target_date - s.index[-1]).days > 4:
            return None
        return s.index[-1], float(s.iloc[-1])


# --------------------------------------------------------------------------
# Factors
# --------------------------------------------------------------------------
@dataclass
class Config:
    mom_lookback: int = 20      # trading sessions (needs lookback+1 closes)
    rate_lookback: int = 60     # yield observations (about three months)
    window: int | None = None   # None = expanding; else most recent N examples
    min_train: int = 104        # two years of weekly examples
    shrink: float = 0.5         # multiply fitted slope(s) by this (1 = plain OLS)


def factors_at(ds: Dataset, cutoff: datetime, cfg: Config) -> dict:
    spx = ds.spx_at(cutoff)
    y = ds.dgs2_at(cutoff)
    if len(spx) <= cfg.mom_lookback or len(y) <= cfg.rate_lookback:
        raise ValueError("Not enough history before cutoff")
    p_t = float(spx.iloc[-1])
    p_lag = float(spx.iloc[-1 - cfg.mom_lookback])
    y_t = float(y.iloc[-1])
    y_lag = float(y.iloc[-1 - cfg.rate_lookback])
    return {
        "baseline_date": spx.index[-1].isoformat(),
        "baseline": p_t,
        "mom_start_date": spx.index[-1 - cfg.mom_lookback].isoformat(),
        "mom_start_level": p_lag,
        "mom": p_t / p_lag - 1.0,
        "dgs2_date": y.index[-1].isoformat(),
        "dgs2": y_t,
        "dgs2_start_date": y.index[-1 - cfg.rate_lookback].isoformat(),
        "dgs2_start": y_lag,
        "dy2": y_t - y_lag,
    }


def friday_origins(start: date, end: date) -> list[datetime]:
    d = start + timedelta(days=(4 - start.weekday()) % 7)
    out = []
    while d <= end:
        out.append(datetime.combine(d, time(12, 0), LONDON).astimezone(UTC))
        d += timedelta(days=7)
    return out


def build_panel(ds: Dataset, cfg: Config, origins: list[datetime]) -> pd.DataFrame:
    """One row per Friday-noon origin: factors, baseline, target and outcome."""
    rows = []
    for o in origins:
        try:
            f = factors_at(ds, o, cfg)
        except ValueError:
            continue
        o_date = o.astimezone(LONDON).date()
        target_date = o_date + timedelta(days=7)
        t = ds.target_close(target_date)
        target_pub = datetime.combine(target_date, SPX_PUBLISH_NY, NEW_YORK).astimezone(UTC)
        row = {"origin": o, "origin_date": o_date, "target_date": target_date,
               "target_pub": target_pub, **f}
        if t is not None:
            row["target_close_date"] = t[0].isoformat()
            row["actual"] = t[1]
            row["ret"] = t[1] / f["baseline"] - 1.0
        rows.append(row)
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------
# Models
# --------------------------------------------------------------------------
MODELS = {
    "unchanged": [],              # benchmark: F = baseline
    "drift": ["const"],           # historical mean weekly return
    "mom": ["const", "mom"],      # momentum
    "rates": ["const", "dy2"],    # 2y yield change only (comparison)
    "mom_rates": ["const", "mom", "dy2"],  # PRIMARY: momentum + 2y yield change
}
PRIMARY_MODEL = "mom_rates"


def fit_predict(train: pd.DataFrame, x_now: dict, model: str, cfg: Config) -> dict:
    cols = MODELS[model]
    if not cols:
        return {"coef": {}, "ret_hat": 0.0, "n_train": len(train)}
    X = np.column_stack([np.ones(len(train)) if c == "const" else train[c].to_numpy()
                         for c in cols])
    yv = train["ret"].to_numpy()
    beta, *_ = np.linalg.lstsq(X, yv, rcond=None)
    beta = beta.copy()
    if len(cols) > 1 and cfg.shrink != 1.0:
        # Shrink slopes towards zero and re-centre the intercept so that the
        # forecast at average factor values stays at the average return:
        # r_hat = mean(r) + shrink * b'(x - mean(x)).
        beta[1:] *= cfg.shrink
        beta[0] = yv.mean() - X[:, 1:].mean(axis=0) @ beta[1:]
    xn = np.array([1.0 if c == "const" else x_now[c] for c in cols])
    return {"coef": dict(zip(cols, map(float, beta))),
            "ret_hat": float(xn @ beta), "n_train": len(train)}


def training_set(panel: pd.DataFrame, cutoff: datetime, cfg: Config) -> pd.DataFrame:
    """Completed examples only: the target close must be published by cutoff."""
    tr = panel[(panel["target_pub"] <= cutoff) & panel["ret"].notna()]
    if cfg.window:
        tr = tr.tail(cfg.window)
    return tr


def backtest(ds: Dataset, cfg: Config, panel: pd.DataFrame | None = None,
             models=None) -> pd.DataFrame:
    models = tuple(MODELS) if models is None else models
    if panel is None:
        panel = build_panel(ds, cfg, friday_origins(ds.spx.index[0], ds.spx.index[-1]))
    out = []
    for _, row in panel[panel["ret"].notna()].iterrows():
        tr = training_set(panel, row["origin"], cfg)
        if len(tr) < cfg.min_train:
            continue
        # Hard check against look-ahead: nothing in training ends after origin.
        assert (tr["target_pub"] <= row["origin"]).all()
        rec = {"origin_date": row["origin_date"], "target_date": row["target_date"],
               "baseline": row["baseline"], "actual": row["actual"], "ret": row["ret"],
               "mom": row["mom"], "dy2": row["dy2"], "n_train": len(tr)}
        for m in models:
            fp = fit_predict(tr, row, m, cfg)
            F = row["baseline"] * (1 + fp["ret_hat"])
            e, marks = accuracy_marks(F, row["actual"])
            rec[f"F_{m}"] = F
            rec[f"E_{m}"] = e
            rec[f"marks_{m}"] = marks
            for k, v in fp["coef"].items():
                rec[f"b_{m}_{k}"] = v
        out.append(rec)
    return pd.DataFrame(out)


def summarise(bt: pd.DataFrame, models=None) -> pd.DataFrame:
    models = [m for m in MODELS if f"E_{m}" in bt] if models is None else models
    rows = []
    for m in models:
        e = bt[f"E_{m}"]
        d = e - bt["E_unchanged"]
        t = (d.mean() / (d.std(ddof=1) / np.sqrt(len(d)))) if m != "unchanged" and d.std() > 0 else np.nan
        rows.append({
            "model": m, "n": len(e),
            "mean_abs_pct_err": e.mean(), "median_abs_pct_err": e.median(),
            "rmse_pct": float(np.sqrt((e ** 2).mean())),
            "mean_marks": bt[f"marks_{m}"].mean(),
            "worst_marks": bt[f"marks_{m}"].min(),
            "beats_unchanged_share": (d < 0).mean() if m != "unchanged" else np.nan,
            "t_stat_vs_unchanged": t,   # negative = lower error than benchmark
        })
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------
# Single forecast at a cutoff (used for the test run and the final run)
# --------------------------------------------------------------------------
@dataclass
class ForecastRecord:
    market: str
    unit: str
    reference_source: str
    information_cutoff_london: str
    target: str
    model: str
    config: dict
    factors: dict
    coefficients: dict
    n_train: int
    expected_return: float
    forecast: float
    forecast_2dp: str
    benchmark_unchanged: float
    calculation: str
    data_last_rows: dict = field(default_factory=dict)
    input_sha256: dict = field(default_factory=dict)
    software: dict = field(default_factory=dict)
    generated_utc: str = ""


def forecast_at(ds: Dataset, cutoff_london: datetime, model: str, cfg: Config) -> ForecastRecord:
    cutoff = cutoff_london.astimezone(UTC)
    o_date = cutoff_london.date()
    start = ds.spx.index[0]
    panel = build_panel(ds, cfg, friday_origins(start, o_date))
    # The current origin is the last row; make sure it is exactly this cutoff.
    f = factors_at(ds, cutoff, cfg)
    tr = training_set(panel, cutoff, cfg)
    assert (tr["target_pub"] <= cutoff).all(), "look-ahead in training set"
    fp = fit_predict(tr, f, model, cfg)
    F = f["baseline"] * (1 + fp["ret_hat"])
    target_date = o_date + timedelta(days=7)
    terms = " + ".join(f"{v:+.6f}*{k}" if k != "const" else f"{v:+.6f}"
                       for k, v in fp["coef"].items()) or "0"
    calc = (f"r_hat = {terms}; with mom={f['mom']:+.6f}, dy2={f['dy2']:+.4f} -> "
            f"r_hat={fp['ret_hat']:+.6f}; F = {f['baseline']:.2f} x (1 {fp['ret_hat']:+.6f}) = {F:.2f}")
    import platform, sys
    return ForecastRecord(
        market="S&P 500 price index", unit="index points",
        reference_source="Official closing price-index level, S&P Dow Jones Indices",
        information_cutoff_london=cutoff_london.isoformat(),
        target=f"Official close on {target_date.isoformat()} (16:00 New York)",
        model=model, config=asdict(cfg), factors=f, coefficients=fp["coef"],
        n_train=fp["n_train"], expected_return=fp["ret_hat"], forecast=F,
        forecast_2dp=f"{F:.2f}", benchmark_unchanged=f["baseline"], calculation=calc,
        data_last_rows={"spx_last_eligible": f["baseline_date"],
                        "spx_last_in_file": ds.spx.index[-1].isoformat(),
                        "dgs2_last_eligible": f["dgs2_date"],
                        "dgs2_last_in_file": ds.dgs2.index[-1].isoformat()},
        input_sha256={p.name: sha256(p) for p in sorted(RAW.glob("*"))},
        software={"python": sys.version.split()[0], "pandas": pd.__version__,
                  "numpy": np.__version__, "platform": platform.platform()},
        generated_utc=datetime.now(UTC).isoformat(timespec="seconds"),
    )


def save_json(obj, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if hasattr(obj, "__dataclass_fields__"):
        obj = asdict(obj)
    path.write_text(json.dumps(obj, indent=2, default=str))
