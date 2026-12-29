import numpy as np
import pandas as pd
import pytest

from efr.evaluation.stats import mean_difference, reality_check
from efr.evaluation.walkforward import ic_weights, pick_winner, ridge_weights
from efr.factors.signals import VARIANTS, month_ends
from efr.portfolio.construct import beta_scaled, buffered

RNG = np.random.default_rng(3)
DAYS = pd.bdate_range("2016-01-01", "2017-12-29")
RET = pd.DataFrame(RNG.normal(0, 0.01, (len(DAYS), 20)), DAYS)
ENDS = month_ends(DAYS)


@pytest.mark.parametrize("name", VARIANTS)
def test_variants_have_no_look_ahead(name):
    changed = RET.copy()
    changed.loc[changed.index > ENDS[14]] = 0.5
    a, b = VARIANTS[name](RET, ENDS, 14), VARIANTS[name](changed, ENDS, 14)
    assert a.notna().all()
    pd.testing.assert_series_equal(a, b)


def test_walk_forward_ignores_the_present_and_future():
    ic = pd.DataFrame(RNG.normal(0, .1, (40, 3)), columns=list("abc"))
    z = [pd.DataFrame(RNG.normal(size=(50, 3)), columns=list("abc")) for _ in range(40)]
    f = [d["a"] * 0.1 + RNG.normal(size=50) for d in z]
    ic2, z2, f2 = ic.copy(), list(z), list(f)
    ic2.iloc[30:] = 9.0
    z2[30:], f2[30:] = [d * -5 for d in z[30:]], [d * -5 for d in f[30:]]
    assert pick_winner(ic, 30) == pick_winner(ic2, 30)
    pd.testing.assert_series_equal(ic_weights(ic, 30), ic_weights(ic2, 30))
    pd.testing.assert_series_equal(ridge_weights(z, f, 30), ridge_weights(z2, f2, 30))


def test_beta_scaling_and_buffer():
    w = beta_scaled(pd.Series({"A": .5, "B": .5, "C": -1.0}), pd.Series({"A": .8, "B": .8, "C": 1.25}))
    assert w["A"] + w["B"] == pytest.approx(1.25) and w["C"] == pytest.approx(-0.8)
    s = pd.Series(range(100), dtype=float)
    b = buffered(s, {75, 20})
    assert len(b) == 11 and 75 in b.index and 20 not in b.index and b.sum() == pytest.approx(1)


def test_mean_difference():
    s = pd.Series([True, False] * 40)
    d = mean_difference(pd.Series(RNG.normal(0, .01, 80)) + s * 0.5, s)
    assert d["mean"] == pytest.approx(0.5, abs=0.02) and d["p"] < 0.001 and d["months_true"] == 40


def test_reality_check_separates_noise_from_skill():
    noise = pd.DataFrame(RNG.normal(size=(83, 12)))
    good = noise.copy()
    good[4] += 0.8
    assert reality_check(noise, 500)["p"] > 0.05
    r = reality_check(good, 500)
    assert r["best"] == 4 and r["p"] < 0.01
