# Agent decision log - session of 3 November 2026

A chronological record of what the agent did, why, and what it corrected.
Console outputs are saved in `outputs/console.txt` and
`test_run/backtest_as_of_cutoff_console.txt`.

## 1. Brief and starter pack

* Read the coursework brief and the group's starter pack. Ran
  `UCL_SP500_Starter_Examples.py`; all printed outputs matched the README.
* Confirmed that the starter-pack score `50 - 5E` equals the brief's
  `50 - min(50, 0.5E/0.1)` (identical for E <= 10 %). The formula is reused in
  `sp500fc.accuracy_marks` and pinned by a test.
* Adopted the starter pack's suggestions: 20-session momentum and a 2-year
  Treasury yield factor, Friday-noon origins and a chronological evaluation.

## 2. Data access

* **Tried to fetch data directly** from Coinbase, Yahoo Finance and FRED. All
  were refused by the workspace network allowlist. Decision: the group
  downloads the files manually, and the agent works only from saved snapshots.
* Inspected the attached files: FRED SP500 (3 Nov 2016 - 30 Oct 2026, 96
  blank holiday rows dropped), S&P DJI export (31 Oct 2016 - 2 Nov 2026) and
  FRED DGS2 (1976 - 30 Oct 2026).
* **Independent source check:** the S&P DJI and FRED closes match exactly on all
  2,511 common dates. The S&P DJI file became the primary series because it is
  the marking source.
* `xlrd` was not installed. The `.xls` file is read with `python-calamine`
  instead (explicit engine, added to requirements).

## 3. Timing decisions

* S&P close usable from 18:00 New York the same day. The Friday-noon baseline is
  therefore Thursday's close.
* DGS2 usable from 16:30 New York on the next bond-market business day.
  Reason: FRED posts H.15 yields the following day, so at Friday noon only
  Wednesday's yield is available. First version used "next weekday"; **revised**
  to "next date with a reported value" so US holidays push publication back.
* Training uses only weeks whose target close was published before the origin.
  An `assert` inside the backtest enforces this at every origin.

## 4. First backtest (20-day momentum, 20-day yield change, plain OLS)

| model | mean marks (412 weeks) |
|---|---|
| unchanged | 40.46 |
| drift | 40.71 |
| mom | 40.63 |
| mom_rates | 40.55 |

Finding: plain OLS factors did **worse than drift**. The momentum slope was
negative (reversal), not positive.

## 5. Exploration (recorded because it creates selection risk)

* Compared momentum lookbacks {5, 10, 20, 60, 120, 250} x yield lookbacks
  {5, 20, 60} on the **pre-hold-out period only**. A 60-observation yield change
  improved `mom_rates` for every momentum lookback. Momentum lookback had no
  consistent winner, so the agent kept the starter pack's 20.
* The follow-up comparison of variants (yield lookback 40/60/80/120, shrinkage
  0.5, 3- and 5-year windows) printed hold-out results alongside pre-hold-out
  results, so the hold-out was **seen** during this step. It is therefore not
  perfectly untouched. The yield factor did not help in the hold-out year.
  Decision: keep both factors, shrink their slopes by 0.5, and report the
  hold-out honestly rather than re-tuning to improve it.

## 6. Bugs found and fixed

1. **Default-argument bug:** `summarise(models=tuple(MODELS))` froze the model
   list when the module loaded, so a newly added model raised `KeyError`.
   Fixed by resolving the list at call time.
2. **Shrinkage bug (affected forecasts):** the first version multiplied the
   slopes by 0.5 but kept the unshrunk intercept, which shifts the forecast away
   from the mean return. Test-run forecast before the fix: 7,683.72. The
   intercept is now re-centred (`r_hat = mean(r) + 0.5*b'(x - mean(x))`). After
   the fix: 7,680.89. A test now pins this property
   (`test_shrinkage_keeps_mean_forecast_at_mean_return`).
3. **Excel date parsing warning:** set `format="mixed"` explicitly.
4. **Chart labels:** direct end-labels in figure 1 overlapped each other and
   duplicated the legend, so they were removed.

## 7. Final settings recommended to the group

`mom` lookback 20, `dy2` lookback 60, expanding window, 104-week minimum, slopes
x 0.5. Primary mean marks 40.72 vs unchanged 40.46 (412 weeks); hold-out
42.24 vs 42.21. Every setting is fixed now, before the final data are seen.

## 8. Test run

Cutoff 23 Oct 2026 12:00 London, target 30 Oct close. Forecast 7,680.89, realised
7,580.07, 43.35 marks (unchanged benchmark 44.50). Truncation check and hand
recalculation both passed. See `test_run/TEST_RUN.md`.

## 9. Checks the group should repeat (human responsibility)

* Re-run `python -m pytest tests -q` on your own machine.
* Recompute the test-run forecast by hand from `test_run/forecast_record.json`
  (baseline x (1 + const + b_mom*mom + b_dy2*dy2)).
* Open the S&P DJI page and confirm a few closes in `data/raw` by eye.

## 10. Stale-data guard (added after a simulated final run)

Running `--cutoff 2026-11-13T12:00` on the 3 Nov files silently produced a
forecast from the 2 Nov close. `run_forecast.py` now stops unless the baseline
is the last weekday before the cutoff (12 Nov) and the 2y yield is at most a few
days older. `--allow-stale` exists for rehearsals only and records the warning.

## 11. Final run, 13 November 2026 (10:43 to 10:48 London)

* The agent fetched FRED SP500 and DGS2 (from 2015) itself at 10:44 through
  the built-in browser on the user's computer, after the user approved the site.
  FRED SP500 ended at 11 Nov; DGS2 ended at 10 Nov (as the timing rules expect).
* The S&P DJI site returned "Access Denied" to the agent's browser, so the user
  downloaded the export manually at about 10:45.
* **Problem found:** the new S&P DJI export covered only one year (12 Nov 2025 to
  12 Nov 2026). **Fix:** the loader now combines all S&P DJI exports in
  `data/raw` and refuses to run if they disagree. The 3 Nov ten-year file and the
  13 Nov file agree to the cent on all 244 shared days; the new file also matches
  FRED on all 251 shared days.
* 3 Nov inputs archived in `data/archive_2026-11-03/`. All 9 tests passed on the
  new data; the pinned test-run forecast (7,680.89) was unchanged.
* Final forecast 7,607.86 from the 12 Nov close of 7,592.40. Freshness,
  truncation and hand-recalculation checks all True. No model setting was changed.
