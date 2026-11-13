# Agent instructions

Agent used: Claude (Anthropic), running as a tool-using agent session with a
Linux workspace, Python, file tools and a shell. Configured model identifier
`claude-opus-5-5`. Session run 3 November 2026 by Jasper on behalf of the group.

## Research goal given to the agent

> Build a transparent, reproducible method that forecasts the official S&P 500
> price-index close on Friday 20 November 2026 (16:00 New York), using
> information available by Friday 13 November 2026 12:00 London. Use one or two
> economically meaningful factors. Compare against an unchanged-price benchmark
> using a chronological backtest with several Friday-noon origins, refitting
> only on information available at each origin. Report errors including
> failures, test sensitivity to key assumptions and describe an adverse scenario.
> Run a separate test forecast on a past week with a known outcome before the
> final run.

## Data boundary

* Only the files in `data/raw/`, downloaded by group members from S&P Dow Jones
  Indices and FRED and attached to the session. The workspace's network
  access to data sites was blocked, so the agent could not fetch data itself.
* No observation may be used unless it was published by the cutoff
  (publication rules in README, "Timing rules").
* No ETFs, futures, total-return indices or other venues.

## Permitted tools

* Python 3 (pandas, numpy, matplotlib, pytest) to inspect data, construct
  factors, fit models, backtest and chart.
* File reading and writing inside the project folder.
* No paid APIs, trading accounts or order execution.

## Required outputs

`src/`, `run_backtest.py`, `run_forecast.py`, `tests/`, `outputs/`, `test_run/`,
README with reproduction steps, and a decision log recording why each choice was
made, the tool inputs and outputs, and every correction.

## Human responsibility

The agent recommends; the group approves. The binding forecast is produced on
13 November by a group member running `run_forecast.py`. All four members review
it before it goes on the report cover.

## Suggested prompt for the final run on 13 November (record the session)

> The files in data/raw were re-downloaded this morning at [times]. Verify their
> hashes and last observation dates, run the test suite, re-run the backtest and
> produce the forecast for cutoff 2026-11-13T12:00 London. Confirm the baseline is
> the 12 November close, both checks pass and the record matches the console
> output. Do not change any model setting. Report anything unexpected.
