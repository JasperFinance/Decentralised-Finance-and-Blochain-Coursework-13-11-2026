# Test run (dress rehearsal) - not the submitted forecast

**Purpose:** to show that the whole pipeline works end to end, using a past
week whose outcome is already known. This is not the binding forecast and must
not appear on the report cover.

| Item | Value |
|---|---|
| Pretend information cutoff | Friday 23 October 2026, 12:00 London (11:00 UTC, BST) |
| Target | Official S&P 500 close, Friday 30 October 2026 |
| Baseline (latest close published by cutoff) | 7,663.43 (Thursday 22 October) |
| 20-session momentum | -0.528 % (24 Sep -> 22 Oct) |
| 60-observation 2y yield change | +0.500 pp (27 Jul -> 21 Oct; Thursday's yield not yet published) |
| Coefficients (expanding fit, 515 completed weeks, slopes x 0.5) | const +0.003724, mom -0.009845, dy2 -0.002994 |
| Expected return | +0.228 % |
| **Test point forecast** | **7,680.89** |
| Realised close (30 Oct) | 7,580.07 |
| Error / accuracy marks | 1.330 % -> **43.35 / 50** |
| Unchanged-price benchmark | 7,663.43 -> 1.100 % -> 44.50 / 50 |

## What this shows

* **The pipeline works.** Data loading, publication-time filtering, factor
  construction, refitting, the forecast and the scoring all run.
* **Both checks passed.** (1) Truncation check: deleting every observation
  published after the cutoff and re-running gives an identical forecast, so no
  future information was used. (2) Hand recalculation from the printed numbers
  matches the program to 1e-9.
* **This week the model lost to the benchmark** (43.35 vs 44.50 marks): the
  model expected a small rise; the index fell 1.1 %. That is a single week and
  is consistent with the backtest, where the model beats "unchanged" in about
  57 % of weeks and gains only about 0.26 marks per week on average.

## Backtest as it would have looked at this cutoff

`backtest_as_of_cutoff/` re-runs the full chronological evaluation using only
origins up to 9 October 2026 (the last week whose target close was known at
noon on 23 October). Summary, primary model vs unchanged price:

| Period | Weeks | Primary mean marks | Unchanged mean marks |
|---|---|---|---|
| Dec 2018 - Oct 2026 | 410 | 40.72 | 40.45 |
| Hold-out (last 52 weeks) | 52 | 42.26 | 42.09 |

## Reproduce

```
python run_forecast.py --cutoff 2026-10-23T12:00 --out test_run --score
python run_backtest.py --until 2026-10-09 --out test_run/backtest_as_of_cutoff
```

Files: `forecast_record.json` (full record with inputs, hashes, checks and
score), `backtest_as_of_cutoff/` (tables and charts),
`backtest_as_of_cutoff_console.txt` (console output).
