import numpy as np
import pandas as pd
import pytest

from efr.evaluation.performance import attribution, max_drawdown
from efr.portfolio.backtest import run
from efr.portfolio.construct import decile_weights
from efr.portfolio.costs import CostModel

D = pd.bdate_range("2020-01-01", periods=5)
FREE = CostModel(0, 0)
NONE = pd.DataFrame({"last_date": pd.to_datetime([]), "final_return": []})


def r(**k):
    return pd.DataFrame(k, index=D, dtype=float)


def test_weights():
    s = pd.Series(range(100), dtype=float)
    lo, ls = decile_weights(s, False), decile_weights(s, True)
    assert len(lo) == 10 and lo.sum() == pytest.approx(1) and lo.index.min() == 90
    assert ls[ls < 0].sum() == pytest.approx(-1) and ls[ls < 0].index.max() == 9
    v = pd.Series(np.where(s.index == 99, 0.5, 1.0), s.index)
    assert decile_weights(s, False, v)[99] == pytest.approx(2 * decile_weights(s, False, v)[98])


def test_trade_day_return_is_not_earned():
    out = run({D[1]: pd.Series({"A": 1.0})}, r(A=[0, .5, .1, 0, 0]), NONE, FREE)
    assert out.index[0] == D[2] and out["net"].iloc[0] == pytest.approx(0.1)


def test_weights_drift():
    out = run({D[0]: pd.Series({"A": .5, "B": .5})}, r(A=[0, 1, 1, 0, 0], B=[0, 0, 0, 0, 0]), NONE, FREE)
    assert (1 + out["net"]).prod() == pytest.approx(0.5 * 4 + 0.5)


def test_short_gains_when_price_falls_and_pays_borrow():
    out = run({D[0]: pd.Series({"A": 1.0, "B": -1.0})}, r(A=[0, 0, 0, 0, 0], B=[0, -.1, 0, 0, 0]), NONE, CostModel(0, 0.252))
    assert out["gross"].iloc[0] == pytest.approx(0.1) and out["net"].iloc[0] == pytest.approx(0.1 - 0.001)


def test_costs_match_value_traded():
    t = {D[0]: pd.Series({"A": 1.0}), D[2]: pd.Series({"B": 1.0})}
    out = run(t, r(A=[0] * 5, B=[0] * 5), NONE, CostModel(10, 0))
    assert out["traded"].iloc[0] == pytest.approx(1) and out["traded"].iloc[1] == pytest.approx(2, abs=0.01)
    assert (1 + out["net"]).prod() == pytest.approx(1 - 0.001 - 0.002, abs=1e-5)


def test_exit_books_final_return_then_cash():
    ex = pd.DataFrame({"last_date": [D[1]], "final_return": [-1.0]}, index=["A"])
    out = run({D[0]: pd.Series({"A": .5, "B": .5})}, r(A=[0, 0, np.nan, np.nan, np.nan], B=[0] * 5), ex, FREE)
    assert list(out["net"].round(6)) == [0, -0.5, 0, 0]


def test_untradable_stock_is_replaced_by_its_side():
    out = run({D[1]: pd.Series({"A": .5, "B": .5})}, r(A=[0, np.nan, np.nan, np.nan, np.nan], B=[0, 0, .1, 0, 0]), NONE, FREE)
    assert out["net"].iloc[0] == pytest.approx(0.1)


def test_drawdown_and_attribution():
    assert max_drawdown(pd.Series([.1, -.5, .2])) == pytest.approx(-0.5)
    f = pd.DataFrame({"m": np.random.default_rng(1).normal(size=60)}, index=pd.period_range("2017-01", periods=60, freq="M"))
    a = attribution(0.01 + 2 * f["m"], f)
    assert a["alpha"] == pytest.approx(0.01) and a["m"] == pytest.approx(2)
