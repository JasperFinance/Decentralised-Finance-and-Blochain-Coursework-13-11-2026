# Final forecast record (binding)

| Item | Value |
|---|---|
| Market | S&P 500 price index |
| Unit | index points |
| Reference source | Official closing level, S&P Dow Jones Indices |
| Target | Official close, Friday 20 November 2026, 16:00 New York (21:00 London) |
| Information cutoff | Friday 13 November 2026, 12:00 London (12:00 UTC) |
| Run time | 13 November 2026, 10:47 London (before the cutoff) |
| **Point forecast** | **7607.86** |

## Values for the report and slides

| Placeholder | Value |
|---|---|
| [FORECAST] | 7,607.86 |
| [BASELINE] | 7,592.40 (official close, Thursday 12 November 2026) |
| [CHANGE] | +15.46 points (+0.20 %) from the baseline |
| [MOM] | -1.96 % (20 sessions, 15 Oct to 12 Nov 2026) |
| [DY2] | +0.56 percentage points (2y yield, 14 Aug to 10 Nov 2026; 4.73 % on 10 Nov) |
| [COEFFICIENTS] | constant +0.003584, momentum -0.009797, yield change -0.003107 (after 0.5 shrinkage; 518 training weeks) |
| [RETURN] | +0.204 % expected one-week return |
| [CALCULATION] | 7,592.40 x (1 + 0.003584 - 0.009797 x (-0.019584) - 0.003107 x 0.56) = 7,607.86 |
| [INTERVAL 80 %] | 7,386.94 to 7,820.79 (empirical, from backtest forecast errors) |
| [INTERVAL 90 %] | 7,304.97 to 7,900.15 |
| [BENCHMARK] | Unchanged price 7,592.40; drift only 7,616.68 |
| [ADVERSE] | A historical 5th-percentile week (-3.7 %) would score about 29.6 marks; a 1st-percentile week (-8.4 %) about 3.1 |

## Backtest at the final run (413 weeks, 7 Dec 2018 to 30 Oct 2026)

| Model | Mean abs error (%) | Mean marks / 50 | Weeks beating unchanged | Last 52 weeks, marks |
|---|---|---|---|---|
| Unchanged price | 1.933 | 40.43 | - | 41.89 |
| Drift only | 1.887 | 40.67 | 59 % | 41.98 |
| Primary (momentum + yield, shrunk) | 1.887 | 40.69 | 57 % | 41.94 |

Sensitivity: primary mean marks 40.60 to 40.87 across all tested settings.

## Data used (frozen 13 November 2026)

| File | Retrieved (London) | Last observation used |
|---|---|---|
| SPDJI_SP500_PerformanceGraphExport.xls | 3 Nov 2026 (10-year export, as of 2 Nov) | history to 2 Nov |
| SPDJI_SP500_PerformanceGraphExport_2026-11-13.xls | 13 Nov 2026, about 10:45 (1-year export, as of 12 Nov) | 12 Nov close 7,592.40 |
| FRED_SP500.csv (cross-check) | 13 Nov 2026, 10:44, fetched by the agent through the user's browser | 11 Nov |
| FRED_DGS2.csv (from 2015) | 13 Nov 2026, 10:44, fetched by the agent through the user's browser | 10 Nov (11 Nov Veterans Day; 12 Nov not yet published at cutoff) |

SHA-256 hashes: `data/SHA256SUMS.txt`. Checks: data fresh, truncation identical,
hand recalculation matches (all True). Full record: `outputs/final/forecast_record.json`.

## Group approval

Approved by: Jasper Boston, Sebastian Hood, Alex Kulkarni, Erik Norregaard.

Approval of 7,607.86 confirmed to the agent by Jasper Boston on behalf of the
group at 11:06 London, 13 November 2026 (before the 12:00 cutoff). The
forecast was not changed after approval.
