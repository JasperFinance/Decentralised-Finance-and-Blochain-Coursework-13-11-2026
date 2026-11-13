# S&P 500 one-week forecast - evidence package

Group coursework, Decentralised Finance and Blockchain 2026/27 (AI Agent Market Forecasting).
Group: Jasper Boston, Sebastian Hood, Alex Kulkarni, Erik Norregaard.

| | |
|---|---|
| Market | S&P 500 **price** index (not total return, ETF or futures) |
| Unit | index points |
| Reference value | official close on Friday 20 November 2026, S&P Dow Jones Indices |
| Information cutoff | Friday 13 November 2026, 12:00 London (12:00 UTC) |
| Final forecast | **7607.86** (run 13 Nov 2026, 10:47 London; see `FINAL_FORECAST.md`) |

> Status (13 Nov 2026, 10:48 London): final forecast produced from data frozen
> on 13 November. Results tables below are from the 3 November build; the final
> backtest figures are in `FINAL_FORECAST.md` and `outputs/`.

## Reproduce in four commands

```
pip install -r requirements.txt
python -m pytest tests -q                                       # 9 independent checks
python run_backtest.py --out outputs                            # backtest, sensitivity, charts
python run_forecast.py --cutoff 2026-11-13T12:00 --out outputs/final
```

Everything runs from the frozen files in `data/raw/`. No internet connection,
API key or AI subscription is needed. Run time is a few seconds.

## Folder contents

| Path | What it is |
|---|---|
| `data/raw/` | Frozen inputs exactly as downloaded (never edited). Hashes in `data/SHA256SUMS.txt` |
| `src/sp500fc.py` | All calculation logic: timing rules, factors, regression, backtest, score |
| `run_backtest.py` | Chronological evaluation vs benchmarks, sensitivity, adverse scenario, charts |
| `run_forecast.py` | One point forecast at a cutoff, with two built-in checks |
| `tests/` | Independent checks (score formula, source agreement, timing, no look-ahead, OLS) |
| `outputs/` | Backtest results on all data to 2 Nov 2026 |
| `test_run/` | Dress rehearsal: 23 Oct cutoff, 30 Oct target (outcome known). See `test_run/TEST_RUN.md` |
| `AGENT_INSTRUCTIONS.md` | Goal, data boundary and permitted tools given to the AI agent |
| `AGENT_DECISION_LOG.md` | What the agent did, why, and the errors it found and fixed |
| `ROLES.md` | Who is responsible for what |
| `FINAL_FORECAST.md` | Binding forecast record and report placeholder values |
| `transcript/` | Run transcript (`RUN_TRANSCRIPT.md`), screenshots and test log |
| `starter_pack_original/` | Unmodified starter pack supplied by a group member (scoring formula reused) |

## Data and sources

| File | Source | Series | Retrieved | Last observation |
|---|---|---|---|---|
| `SPDJI_SP500_PerformanceGraphExport.xls` | S&P Dow Jones Indices, S&P 500 page, Performance -> Export (Price Return, USD) | S&P 500 daily close | 3 Nov 2026 (file "As of: Nov 02, 2026") | 2 Nov 2026 |
| `FRED_SP500.csv` | FRED, series SP500 (https://fred.stlouisfed.org/series/SP500) | S&P 500 daily close (cross-check) | 3 Nov 2026 | 30 Oct 2026 |
| `FRED_DGS2.csv` | FRED, series DGS2 (https://fred.stlouisfed.org/series/DGS2), from Federal Reserve H.15 | 2-year Treasury constant-maturity yield, % | 3 Nov 2026 | 30 Oct 2026 |

*Group to confirm exact retrieval times and add screenshots of each page to `data/screenshots/`.*

Source check: the official S&P DJI and FRED closes agree to the cent on all
2,511 overlapping trading days (test `test_official_and_fred_closes_agree`).
The S&P DJI file is the primary series because it is the marking source.

Redistribution: FRED/S&P data terms may restrict redistribution. If so, replace
`data/raw/` in the public ZIP with a labelled sample and keep the full files for
the marker on request.

## Timing rules (information boundary)

All times are timezone aware (`Europe/London`, `America/New_York`, UTC).

* **Forecast origin:** Friday 12:00 London. The US market has not opened, so
  the latest usable close is **Thursday's**.
* **S&P 500 close** for day *d* is treated as published at 18:00 New York on *d*
  (two hours after the 16:00 close).
* **DGS2** for day *d* is treated as published at 16:30 New York on the **next
  bond-market business day** (FRED posts H.15 values the following day). So at
  Friday noon the latest usable yield is **Wednesday's**. This is conservative.
  Treasury.gov publishes the same yields on the evening of the same day, so the
  group may switch to that source for the final run if it documents it.
* **Training data:** at each origin only weeks whose *target close* was already
  published are used. The previous Friday's target (this Friday's close) is
  therefore excluded.
* **Target:** official close seven days after the origin. If that day is a
  market holiday the latest official close before it is used (brief rule).

## Method

### Factors (computable definitions)

| Factor | Formula | Source | Frequency / lookback | Expected sign | Mechanism |
|---|---|---|---|---|---|
| `mom` - 20-session price momentum | `P_t / P_{t-20} - 1` (21 closes) | S&P DJI closes | daily, 20 sessions | tested, not assumed | Continuation (slow information diffusion, trend-following flows) **or** short-horizon reversal (liquidity provision, overreaction). The data decide. |
| `dy2` - 2y yield change | `y_t - y_{t-60}` in percentage points | FRED DGS2 | daily, 60 observations (~3 months) | negative | Rising 2-year yields signal tighter expected Fed policy and a higher discount rate, which lowers equity valuations, and the repricing is gradual. |

`P_t` = latest close published by the cutoff; `y_t` = latest yield published by the cutoff.

### Mapping to a level

1. Weekly return target: `r = P_target / P_baseline - 1`.
2. At each origin, fit OLS `r = a + b1*mom + b2*dy2` on every completed week
   since late 2016 (expanding window, 104-week minimum).
3. **Shrinkage:** slopes are multiplied by 0.5 and the intercept is re-centred
   so that at average factor values the forecast equals the average weekly
   return: `r_hat = mean(r) + 0.5 * b'(x - mean(x))`. This reflects the weak
   statistical evidence for the slopes (see results). Sensitivity to 0-1 is reported.
4. `F = P_baseline * (1 + r_hat)`. No discretionary adjustment.

### Benchmarks

* `unchanged`: `F = P_baseline` (required benchmark).
* `drift`: `F = P_baseline * (1 + mean historical weekly return)`.
* `mom` and `rates`: each factor on its own (to show each one's contribution).

## Results (origins 7 Dec 2018 - 23 Oct 2026, 412 weeks)

| Model | Mean abs % error | Mean marks / 50 | Beats unchanged | t vs unchanged |
|---|---|---|---|---|
| unchanged | 1.926 | 40.46 | - | - |
| drift | 1.880 | 40.71 | 59 % | -3.02 |
| mom only | 1.888 | 40.67 | 59 % | -2.36 |
| rates only | 1.871 | 40.76 | 58 % | -3.19 |
| **mom + rates (primary, shrink 0.5)** | **1.880** | **40.72** | **57 %** | **-2.58** |

Hold-out, last 52 weeks (31 Oct 2025 - 23 Oct 2026): unchanged 42.21, drift 42.29,
primary 42.24 marks.

Plain reading:
* Every model beats "unchanged" over the full period, mostly because the index
  rose on average (drift). The gain is small: about a quarter of a mark per week.
* The momentum slope has been **negative** since 2021 (mild one-week reversal),
  the opposite of the continuation hypothesis in the starter primer. Its sign
  is unstable before 2021 (`outputs/fig2_coefficient_paths.png`).
* The 2-year-yield slope is consistently **negative**, as the mechanism predicts.
  It helped before the hold-out but not in the hold-out year.
* The factors add almost nothing beyond drift. That is why their slopes are
  shrunk, and it is an honest result to report.
* Failures: the worst weeks (March 2020, `outputs/worst_weeks.csv`) score 0
  marks for every model, because no slow factor anticipates a crash.

### Sensitivity (`outputs/sensitivity.csv`)

Primary mean marks stay in the range 40.64 to 40.90 across shrinkage 0-1, momentum
lookback 5-60, yield lookback 20-120 and 3-year, 5-year or expanding windows. The
forecast is not fragile to any single setting.

### Adverse scenario (`outputs/risk_and_intervals.json`)

* Empirical 90 % interval for the weekly return forecast error: about -4.0 % to +3.9 %.
* If the target week matches the historical 5th-percentile week (-3.6 %), the
  score would be about 30 marks. A 1st-percentile week (-8.4 %) would score about 3 marks.

### Known limitations and selection risk

* The 60-observation yield lookback was chosen after comparing 20, 40, 60, 80
  and 120 on the pre-hold-out period (see `AGENT_DECISION_LOG.md`). That is a
  mild data-mining risk, which is why the hold-out is reported separately.
* The drift comes from a strong bull decade (2016-2026) and may overstate the
  forward-looking expected return.
* The publication times are rule-based assumptions, not archived release
  timestamps.
* Ten years of weekly data (about 515 weeks) is a small sample for return predictability.

## Final-day procedure (Friday 13 November 2026, before 12:00 London)

1. Re-download the three files from the same pages (S&P DJI export, FRED
   SP500, FRED DGS2). Save them with the **same file names** into `data/raw/`
   (keep the 3 Nov versions in `data/archive_2026-11-03/`). Screenshot each page
   and note the retrieval time.
2. `cd data/raw && sha256sum * > ../SHA256SUMS.txt`
3. `python -m pytest tests -q`. The last test pins the test-run forecast, so it
   will still pass with new data only if history did not change. If it fails,
   investigate before continuing.
4. `python run_backtest.py --out outputs`
5. `python run_forecast.py --cutoff 2026-11-13T12:00 --out outputs/final`
   It stops with "STALE DATA" unless the baseline is the **12 November 2026** close.
   Check all three checks (fresh, truncation, hand_recalc) are True.
6. Group approval: all four members review `outputs/final/forecast_record.json`
   and agree. Copy the 2-decimal forecast onto the report cover exactly.
7. Freeze: zip the folder. Do not re-run after 12:00.

## Software

Python 3.13.18, pandas 3.0.5, numpy 2.5.3, python-calamine 0.8.2,
matplotlib 3.11.2, pytest 9.1.1 (Linux). Each forecast record also stores the
versions it ran with.
