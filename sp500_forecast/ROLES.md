# Roles (draft for group agreement)

Roles were assigned at random on 3 November 2026 (Python `random.seed(20261103)`,
shuffle of the four names against four roles). The contribution statement must
describe what each person **actually** did and checked, so edit this file as
work happens.

| Member | Role | Owns | Independent check they perform |
|---|---|---|---|
| Alex Kulkarni | Data & timing lead | Downloading and freezing data on 13 Nov, screenshots, retrieval times, publication-time rules | Confirms a sample of closes against the S&P DJI website; confirms the baseline date is 12 Nov |
| Erik Norregaard | Modelling lead | Factor definitions, regression and shrinkage, final forecast calculation | Recalculates the final forecast by hand from the forecast record |
| Sebastian Hood | Validation lead | Backtest, benchmark comparison, sensitivity, adverse scenario | Re-runs the whole pipeline on his own machine and confirms identical outputs |
| Jasper Boston | Agent workflow & reproducibility lead | Agent session, instructions, decision log, transcript/screenshots, README, evidence ZIP | Runs the test suite from a clean unzip of the final ZIP |

Everyone: be able to explain the model, the benchmark and the timing rules in
the presentation Q&A, and approve the final forecast.
