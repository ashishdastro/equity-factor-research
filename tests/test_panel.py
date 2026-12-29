import pandas as pd
import pytest

from efr.data.alpaca import clean, request_plan
from efr.data.membership import load_intervals
from efr.data.panel import assign_ids, build_panel, corrected_returns


def bars(dates, closes, volume=100.0):
    return pd.DataFrame({"date": pd.to_datetime(dates), "close": closes, "volume": volume})


D = ["2020-01-02", "2020-01-03", "2020-01-06"]


def test_clean_drops_no_trade_days_and_unrelated_stretches():
    b = pd.concat([bars(["2019-01-02"], [5.0]), bars(D, [10.0, 11.0, 12.0])])
    b.loc[b["date"] == "2020-01-06", "volume"] = 0
    out = clean(b, pd.Timestamp("2020-01-02"), pd.NaT, exact=False)
    assert list(out["close"]) == [10.0, 11.0]


def panel(plan, raw):
    plan = pd.DataFrame(plan, columns=["ticker", "start_date", "end_date"])
    plan[["start_date", "end_date"]] = plan[["start_date", "end_date"]].apply(pd.to_datetime)
    adj = {i: b.assign(close=b["close"]) for i, b in raw.items()}
    return build_panel(plan, assign_ids(plan, raw), raw, adj)


def events(**kw):
    return pd.DataFrame([{"date": pd.Timestamp("2020-01-03"), "shares": 1.0, "children": "", "cash": 0.0, **kw}])


def test_spin_off_return_counts_the_child():
    p = panel([["P", "2020-01-01", None]], {0: bars(D, [100.0, 80.0, 80.0])})
    out, _ = corrected_returns(p, events(old_ticker="P", new_ticker="P", children="K:0.5"), {"K": bars(D[1:], [44.0, 45.0])})
    assert out["ret"].iloc[1] == pytest.approx(0.02)   # (80 + 0.5 * 44) / 100 - 1, not -20%
    assert out["ret"].iloc[2] == pytest.approx(0.0)


def test_missing_child_price_is_reported_not_guessed():
    p = panel([["P", "2020-01-01", None]], {0: bars(D, [100.0, 80.0, 80.0])})
    _, log = corrected_returns(p, events(old_ticker="P", new_ticker="P", children="K:0.5"), {"K": bars(D[2:], [45.0])})
    assert log["status"].iloc[0] == "no child price"


def test_ticker_change_joins_two_histories():
    p = panel([["OLD", "2020-01-01", "2020-01-03"], ["NEW", "2020-01-03", None]],
              {0: bars(D[:1], [50.0]), 1: bars(D[1:], [55.0, 55.0])})
    out, log = corrected_returns(p, events(old_ticker="OLD", new_ticker="NEW"), {})
    assert out["security_id"].nunique() == 1 and log["status"].iloc[0] == "linked"
    assert out["ret"].iloc[1] == pytest.approx(0.10)


def test_overrides_replace_only_overlapping_spells():
    p = request_plan(load_intervals())
    assert (p["ticker"] == "IR").sum() == 2
    assert not p.duplicated(["ticker", "start_date"]).any()


def test_second_source_replaces_only_large_unreviewed_gaps():
    from efr.data.panel import use_second_source
    d = pd.to_datetime(["2020-03-12", "2020-03-13", "2020-03-16"])
    p = pd.DataFrame({"ticker": "X", "date": d, "ret": [-0.15, 0.10, 0.02]})
    other = pd.DataFrame({"ticker": "X", "date": d, "other_ret": [-0.31, 0.101, 0.05]})
    out, log = use_second_source(p, other, {("X", d[2])})
    assert out["ret"].tolist() == [-0.31, 0.10, 0.02]
    assert len(log) == 1
