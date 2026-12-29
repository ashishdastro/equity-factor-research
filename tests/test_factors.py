import numpy as np
import pandas as pd
import pytest

from efr.evaluation.forward import forward_return
from efr.evaluation.stats import buckets, newey_west_mean, rank_ic
from efr.factors.signals import SIGNALS, low_volatility, market_beta, momentum, month_ends, reversal, standardize

DAYS = pd.bdate_range("2016-01-01", "2017-12-29")
RNG = np.random.default_rng(0)
RET = pd.DataFrame(RNG.normal(0, 0.01, (len(DAYS), 30)), DAYS, [f"S{i}" for i in range(30)])
ENDS = month_ends(DAYS)
NO_EXITS = pd.DataFrame({"last_date": pd.to_datetime([]), "final_return": []})


@pytest.mark.parametrize("name", SIGNALS)
def test_no_look_ahead(name):
    """Changing every return after the signal date must not change the signal."""
    t = 14
    changed = RET.copy()
    changed.loc[changed.index > ENDS[t]] = 0.5
    pd.testing.assert_series_equal(SIGNALS[name](RET, ENDS, t), SIGNALS[name](changed, ENDS, t))


def test_momentum_skips_the_latest_month_and_reversal_uses_only_it():
    t = 14
    changed = RET.copy()
    changed.loc[(changed.index > ENDS[t - 1]) & (changed.index <= ENDS[t])] = 0.02
    pd.testing.assert_series_equal(momentum(RET, ENDS, t), momentum(changed, ENDS, t))
    expected = -((1.02 ** ((DAYS > ENDS[t - 1]) & (DAYS <= ENDS[t])).sum()) - 1)
    assert reversal(changed, ENDS, t).iloc[0] == pytest.approx(expected)


def test_momentum_value():
    window = RET[(DAYS > ENDS[2]) & (DAYS <= ENDS[13])]["S0"]
    assert momentum(RET, ENDS, 14)["S0"] == pytest.approx((1 + window).prod() - 1)


def test_short_history_is_excluded():
    r = RET.copy()
    r.loc[r.index <= ENDS[8], "S0"] = np.nan
    assert np.isnan(momentum(r, ENDS, 14)["S0"]) and np.isnan(low_volatility(r, ENDS, 14)["S0"])
    assert momentum(r, ENDS, 14).notna().sum() == 29


def test_low_volatility_prefers_calm_stocks():
    r = RET.copy()
    r["S1"] *= 0.1
    assert low_volatility(r, ENDS, 14).idxmax() == "S1"


def test_beta():
    m = RET["S0"]
    r = pd.DataFrame({"A": 1.5 * m, "B": 0.5 * m + 0.001})
    b = market_beta(r, m, ENDS[14])
    assert b["A"] == pytest.approx(1.5) and b["B"] == pytest.approx(0.5)


def test_forward_return_starts_after_signal_and_books_exits():
    a, b = ENDS[14], ENDS[15]
    r = RET.copy()
    mid = DAYS[(DAYS > a)][4]
    r.loc[r.index > mid, ["S0", "S1"]] = np.nan
    ex = pd.DataFrame({"last_date": [mid, mid], "final_return": [-1.0, 0.0]}, index=["S0", "S1"])
    f = forward_return(r, a, b, ex)
    assert f["S0"] == pytest.approx(-1.0)
    assert f["S1"] == pytest.approx((1 + RET.loc[(DAYS > a) & (DAYS <= mid), "S1"]).prod() - 1)
    assert f["S2"] == pytest.approx((1 + RET.loc[(DAYS > a) & (DAYS <= b), "S2"]).prod() - 1)


def test_ic_and_buckets():
    x = pd.Series(range(100), dtype=float)
    assert rank_ic(x, x ** 3) == pytest.approx(1) and rank_ic(x, -x) == pytest.approx(-1)
    b = buckets(x)
    assert b.value_counts().eq(10).all() and b.iloc[0] == 1 and b.iloc[-1] == 10
    assert standardize(x).mean() == pytest.approx(0)


def test_noise_is_rarely_significant():
    p = [newey_west_mean(pd.Series(RNG.normal(size=83)))["p"] for _ in range(400)]
    assert 0.02 < np.mean(np.array(p) < 0.05) < 0.11
