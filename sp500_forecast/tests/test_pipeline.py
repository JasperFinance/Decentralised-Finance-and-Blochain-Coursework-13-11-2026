"""Independent checks. Run with:  python -m pytest tests -q"""
import sys
from datetime import datetime, date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import sp500fc as S  # noqa: E402


@pytest.fixture(scope="module")
def ds():
    return S.Dataset.load()


def test_accuracy_matches_brief_and_starter_pack():
    # Starter pack worked example: 6279.35 vs 6259.75 -> 48.43 marks
    e, m = S.accuracy_marks(6279.35, 6259.75)
    assert round(e, 6) == 0.313112 and m == 48.43
    assert S.accuracy_marks(101, 100)[1] == 45.0      # 1% -> 45
    assert S.accuracy_marks(110, 100)[1] == 0.0       # capped at 50 lost


def test_official_and_fred_closes_agree(ds):
    common = ds.spx.index.intersection(ds.fred_spx.index)
    assert len(common) > 2400
    diff = (ds.spx.loc[common] - ds.fred_spx.loc[common]).abs()
    assert diff.max() < 0.005


def test_friday_noon_sees_thursday_close_not_friday(ds):
    cutoff = datetime(2026, 10, 23, 12, 0, tzinfo=S.LONDON)
    spx = ds.spx_at(cutoff.astimezone(S.UTC))
    assert spx.index[-1] == date(2026, 10, 22)


def test_friday_noon_does_not_see_thursday_yield(ds):
    cutoff = datetime(2026, 10, 23, 12, 0, tzinfo=S.LONDON)
    y = ds.dgs2_at(cutoff.astimezone(S.UTC))
    assert y.index[-1] == date(2026, 10, 21)


def test_momentum_uses_lookback_plus_one_closes(ds):
    cfg = S.Config()
    cutoff = datetime(2026, 10, 23, 12, 0, tzinfo=S.LONDON).astimezone(S.UTC)
    f = S.factors_at(ds, cutoff, cfg)
    spx = ds.spx_at(cutoff)
    manual = spx.iloc[-1] / spx.iloc[-21] - 1
    assert f["mom"] == pytest.approx(manual, abs=1e-15)


def test_no_training_target_after_origin(ds):
    cfg = S.Config()
    panel = S.build_panel(ds, cfg, S.friday_origins(ds.spx.index[0], date(2026, 10, 23)))
    o = panel["origin"].iloc[-1]
    tr = S.training_set(panel, o, cfg)
    assert (tr["target_pub"] <= o).all()
    # The previous Friday's target (this Friday's close) must be excluded
    assert tr["target_date"].max() <= o.astimezone(S.LONDON).date() - pd.Timedelta(days=7)


def test_shrinkage_keeps_mean_forecast_at_mean_return(ds):
    cfg = S.Config(shrink=0.5)
    panel = S.build_panel(ds, cfg, S.friday_origins(ds.spx.index[0], date(2026, 10, 23)))
    tr = panel.dropna(subset=["ret"])
    xbar = {"mom": tr["mom"].mean(), "dy2": tr["dy2"].mean()}
    fp = S.fit_predict(tr, xbar, "mom_rates", cfg)
    assert fp["ret_hat"] == pytest.approx(tr["ret"].mean(), abs=1e-12)


def test_ols_matches_numpy_polyfit_for_one_factor(ds):
    cfg = S.Config(shrink=1.0)
    panel = S.build_panel(ds, cfg, S.friday_origins(ds.spx.index[0], date(2026, 10, 23)))
    tr = panel.dropna(subset=["ret"])
    fp = S.fit_predict(tr, {"mom": 0.0}, "mom", cfg)
    slope, intercept = np.polyfit(tr["mom"], tr["ret"], 1)
    assert fp["coef"]["mom"] == pytest.approx(slope, rel=1e-9)
    assert fp["coef"]["const"] == pytest.approx(intercept, rel=1e-9)


def test_test_run_forecast_is_reproducible(ds):
    rec = S.forecast_at(ds, datetime(2026, 10, 23, 12, 0, tzinfo=S.LONDON), "mom_rates", S.Config())
    assert rec.forecast_2dp == "7680.89"
