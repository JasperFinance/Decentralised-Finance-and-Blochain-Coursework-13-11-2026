# %% Cell 1. A historical benchmark and its accuracy score.
def accuracy(forecast, actual):
    if forecast <= 0 or actual <= 0:
        raise ValueError("Use positive index levels")
    error_pct = 100.0 * abs(forecast - actual) / actual
    marks = max(0.0, 50.0 - 5.0 * error_pct)
    return error_pct, marks

baseline = 6279.35
actual = 6259.75
forecast = baseline
error_pct, marks = accuracy(forecast, actual)

print(f"Unchanged forecast = {forecast:.2f}")
print(f"Error = {error_pct:.6f} per cent")
print(f"Accuracy marks = {marks:.2f}")

# %% Cell 2. Twenty return intervals need twenty one closes.
def momentum_from_closes(closes, lookback=20):
    if lookback < 1 or len(closes) <= lookback:
        raise ValueError("Need lookback plus one closes")
    if any(price <= 0 for price in closes):
        raise ValueError("Use positive index levels")
    return closes[-1] / closes[-1 - lookback] - 1.0

# Synthetic index points, not observed S&P 500 data.
closes = [5000.0 + 10.0 * day for day in range(21)]
momentum = momentum_from_closes(closes)

print(f"Number of closes = {len(closes)}")
print(f"Latest close = {closes[-1]:.2f}")
print(f"Momentum = {100.0 * momentum:.2f} per cent")

# %% Cell 3. Map an illustrative return to index points.
def forecast_level(baseline, expected_return):
    if baseline <= 0 or expected_return <= -1:
        raise ValueError("Forecast level must be positive")
    return baseline * (1.0 + expected_return)

baseline = closes[-1]
intercept = 0.001
coefficient = 0.05
factor_contribution = coefficient * momentum
expected_return = intercept + factor_contribution
illustrative_forecast = forecast_level(baseline, expected_return)

print(f"Factor contribution = {factor_contribution:.3f}")
print(f"Predicted return = {expected_return:.3f}")
print(f"Illustrative level = {illustrative_forecast:.2f}")

# %% Cell 4. Both observation and publication must precede cutoff.
from datetime import datetime

def eligible(observed_at, published_at, cutoff):
    return observed_at <= cutoff and published_at <= cutoff

# All example timestamps are UTC and timezone aware.
cutoff = datetime.fromisoformat("2026-11-13T12:00:00+00:00")
close = datetime.fromisoformat("2026-11-12T21:00:00+00:00")
on_time = datetime.fromisoformat("2026-11-13T09:00:00+00:00")
late = datetime.fromisoformat("2026-11-13T12:01:00+00:00")
unfinished = datetime.fromisoformat("2026-11-13T21:00:00+00:00")
next_day = datetime.fromisoformat("2026-11-14T09:00:00+00:00")

print("Published before noon =", eligible(close, on_time, cutoff))
print("Published after noon =", eligible(close, late, cutoff))
print("Incomplete training target =",
      eligible(unfinished, next_day, cutoff))
