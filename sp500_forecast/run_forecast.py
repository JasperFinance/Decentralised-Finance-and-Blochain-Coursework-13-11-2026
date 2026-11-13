"""Produce one point forecast at an information cutoff.

Usage
    python run_forecast.py --cutoff 2026-11-13T12:00 --out outputs/final
    python run_forecast.py --cutoff 2026-10-23T12:00 --out test_run --score

The cutoff is read as Europe/London local time. The target is the official
S&P 500 close seven days later (16:00 New York).

Two independent checks run every time:
  1. Truncation check: the forecast is recomputed from a copy of the data
     with every observation published after the cutoff deleted. The two
     results must be identical, which shows no future information was used.
  2. Hand recalculation: the level is recomputed from the printed baseline,
     factor values and coefficients, and must match to 1e-9.
"""
import argparse
import sys
from dataclasses import asdict, replace
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
import sp500fc as S  # noqa: E402


def truncated(ds: S.Dataset, cutoff) -> S.Dataset:
    keep_p = ds.spx_pub <= cutoff
    keep_y = ds.dgs2_pub <= cutoff
    return S.Dataset(ds.spx[keep_p], ds.spx_pub[keep_p], ds.dgs2[keep_y], ds.dgs2_pub[keep_y])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cutoff", required=True, help="London local time, e.g. 2026-11-13T12:00")
    ap.add_argument("--out", default="outputs/final")
    ap.add_argument("--model", default=S.PRIMARY_MODEL, choices=list(S.MODELS))
    ap.add_argument("--score", action="store_true", help="score against the realised close if it is in the data")
    ap.add_argument("--allow-stale", action="store_true",
                    help="run even if the data do not reach the day before the cutoff (rehearsals only)")
    a = ap.parse_args()

    cutoff_london = datetime.fromisoformat(a.cutoff).replace(tzinfo=S.LONDON)
    cfg = S.Config()
    ds = S.Dataset.load()
    rec = S.forecast_at(ds, cutoff_london, a.model, cfg)

    # Check 0: freshness. The baseline must be the last weekday before the
    # cutoff date (Thursday for a Friday cutoff), and the yield no more than
    # three weekdays old. Stale files would otherwise give a valid-looking but
    # weaker forecast. A US market holiday on that Thursday would need
    # --allow-stale plus a note in the record.
    expected = cutoff_london.date() - S.timedelta(days=1)
    while expected.weekday() >= 5:
        expected -= S.timedelta(days=1)
    base_d = S.date.fromisoformat(rec.factors["baseline_date"])
    y_d = S.date.fromisoformat(rec.factors["dgs2_date"])
    fresh_ok = base_d == expected and (expected - y_d).days <= 5
    if not fresh_ok:
        msg = (f"STALE DATA: baseline close is {base_d} (expected {expected}); "
               f"latest usable 2y yield is {y_d}. Re-download data/raw first.")
        if not a.allow_stale:
            sys.exit(msg)
        print("WARNING -", msg)

    # Check 1: truncation
    ds_t = truncated(ds, cutoff_london.astimezone(S.UTC))
    rec_t = S.forecast_at(ds_t, cutoff_london, a.model, cfg)
    trunc_ok = abs(rec.forecast - rec_t.forecast) < 1e-9 and rec.coefficients == rec_t.coefficients

    # Check 2: hand recalculation from the reported numbers
    f, b = rec.factors, rec.coefficients
    r = b.get("const", 0.0) + b.get("mom", 0.0) * f["mom"] + b.get("dy2", 0.0) * f["dy2"]
    hand = f["baseline"] * (1 + r)
    hand_ok = abs(hand - rec.forecast) < 1e-9

    out = asdict(rec)
    out["checks"] = {"data_fresh": fresh_ok, "truncation_identical": trunc_ok, "hand_recalculation_matches": hand_ok,
                     "hand_recalculated_forecast": hand}
    # Benchmarks at the same cutoff, for context
    out["same_cutoff_other_models"] = {
        m: S.forecast_at(ds, cutoff_london, m, cfg).forecast for m in S.MODELS}

    if a.score:
        t = ds.target_close(datetime.fromisoformat(rec.target.split()[3]).date())
        if t is None:
            out["score"] = "target close not in data yet"
        else:
            e, marks = S.accuracy_marks(rec.forecast, t[1])
            e0, marks0 = S.accuracy_marks(rec.benchmark_unchanged, t[1])
            out["score"] = {"actual_date": t[0].isoformat(), "actual": t[1],
                            "abs_pct_error": e, "accuracy_marks": marks,
                            "unchanged_abs_pct_error": e0, "unchanged_accuracy_marks": marks0}

    out_dir = Path(a.out)
    S.save_json(out, out_dir / "forecast_record.json")

    print(f"Market        : {rec.market} ({rec.unit})")
    print(f"Cutoff        : {rec.information_cutoff_london}")
    print(f"Target        : {rec.target}")
    print(f"Baseline      : {f['baseline']:.2f} (close {f['baseline_date']})")
    print(f"Momentum      : {f['mom']:+.4%} ({f['mom_start_date']} -> {f['baseline_date']})")
    print(f"2y yield chg  : {f['dy2']:+.3f} pp ({f['dgs2_start_date']} -> {f['dgs2_date']})")
    print(f"Coefficients  : {b}  (n_train={rec.n_train}, shrink={cfg.shrink})")
    print(f"Calculation   : {rec.calculation}")
    print(f"POINT FORECAST: {rec.forecast_2dp}")
    print(f"Checks        : fresh={fresh_ok}, truncation={trunc_ok}, hand_recalc={hand_ok}")
    if a.score and isinstance(out.get("score"), dict):
        s = out["score"]
        print(f"Realised      : {s['actual']:.2f} on {s['actual_date']}")
        print(f"Error / marks : {s['abs_pct_error']:.4f}% -> {s['accuracy_marks']:.2f} / 50 "
              f"(unchanged benchmark: {s['unchanged_abs_pct_error']:.4f}% -> {s['unchanged_accuracy_marks']:.2f})")
    print(f"Saved         : {out_dir / 'forecast_record.json'}")
    if not (trunc_ok and hand_ok):
        sys.exit("CHECK FAILED")


if __name__ == "__main__":
    main()
