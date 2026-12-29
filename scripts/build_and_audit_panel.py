"""Build the price panel and test it against the acceptance rules in docs/data_audit.md.

Price-change checks use development data only. For the holdout, only coverage and identity are checked.
"""
import sys

import pandas as pd

from efr.config import HOLDOUT_START, PROCESSED, RAW, REFERENCE
from efr.data.alpaca import fetch_bars, request_plan
from efr.data.audit import spell_coverage
from efr.data.membership import load_intervals
from efr.data.panel import assign_ids, build_panel, corrected_returns, load_spells, use_second_source


def load_events(end):
    """Reviewed events, plus spin-offs in Alpaca's own list that the reviewed file does not cover."""
    e = pd.read_csv(REFERENCE / "return_events.csv", keep_default_na=False)
    ca = pd.read_parquet(RAW / "corporate_actions.parquet")
    s = ca[ca["type"] == "spin_offs"]
    auto = pd.DataFrame({"date": s["ex_date"], "old_ticker": s["source_symbol"], "new_ticker": s["source_symbol"], "shares": 1.0,
                         "children": s["new_symbol"].str.replace(r"\.WI$", "", regex=True) + ":" + (s["new_rate"] / s["source_rate"]).astype(str),
                         "cash": 0.0, "note": "from Alpaca"})
    e = pd.concat([e, auto]).drop_duplicates(["date", "old_ticker"])
    e["date"] = pd.to_datetime(e["date"])
    return e[e["date"] <= end]


def yahoo_returns():
    """Daily total returns from the Yahoo audit's cache, only for spells where Yahoo has the right company."""
    s = pd.read_csv(PROCESSED / "yahoo_spells.csv", parse_dates=["start_date", "end_date"])
    out = []
    # DuPont de Nemours is Yahoo's DD from June 2019; before that the ticker was the old DuPont
    use = s["name_ok"].eq(True) | ((s["symbol"] == "DD") & s["end_date"].isna())
    for r in s[use].itertuples():
        f = RAW / "yahoo" / f"{r.symbol}.parquet"
        start = max(r.start_date, pd.Timestamp("2016-01-05"))
        if f.exists():
            b = pd.read_parquet(f).sort_values("date")
            b = b.assign(ticker=r.ticker, other_ret=b["adj_close"].pct_change())
            out.append(b[(b["date"] >= start) & (pd.isna(r.end_date) | (b["date"] < r.end_date))][["ticker", "date", "other_ret"]])
    y = pd.concat(out).dropna().drop_duplicates(["ticker", "date"])
    for x in pd.read_csv(REFERENCE / "second_source_exceptions.csv", parse_dates=["start_date", "end_date"]).itertuples():
        y = y[~((y["ticker"] == x.ticker) & y["date"].between(x.start_date, x.end_date))]
    return y


def main(end):
    PROCESSED.mkdir(parents=True, exist_ok=True)
    plan = request_plan(load_intervals())
    plan = plan[plan["start_date"] <= end].reset_index(drop=True)
    raw, adj = load_spells(plan, "raw", end), load_spells(plan, "all", end)
    cal = pd.DatetimeIndex(fetch_bars(["SPY"], "raw", "", end)["SPY"]["date"])
    ids = assign_ids(plan, raw)
    panel = build_panel(plan, ids, raw, adj)
    for r in pd.read_csv(REFERENCE / "close_fixes.csv", parse_dates=["date"]).itertuples():
        m = (panel["ticker"] == r.ticker) & (panel["date"] == r.date) & (panel["close"].sub(r.vendor_close).abs() < 0.005)
        if m.sum() != 1:
            raise ValueError(f"close fix for {r.ticker} does not match one row")
        panel.loc[m, ["close", "adj_close"]] *= r.close / r.vendor_close
    events = load_events(end)
    kids = sorted({c.split(":")[0] for s in events["children"] for c in s.split(";") if c})
    panel, log = corrected_returns(panel, events, fetch_bars(kids, "raw", "-", end))
    reviewed = {(t, d) for d, a, b in zip(events["date"], events["old_ticker"], events["new_ticker"]) for t in (a, b)}
    panel, swaps = use_second_source(panel, yahoo_returns(), reviewed)
    swaps.to_csv(PROCESSED / "second_source_log.csv", index=False)
    print("returns taken from the second source, by year:", swaps.groupby(swaps["date"].dt.year).size().to_dict())
    log["changed"] = (log["ret"] - log["vendor_ret"]).abs() > 0.02
    log.to_csv(PROCESSED / "return_events_log.csv", index=False)
    dev = log["date"] < HOLDOUT_START
    print("events, development:\n", log[dev].round(4).to_string())
    print("events, holdout (returns not shown):\n", log[~dev][["date", "old", "new", "status", "changed"]].to_string())

    unmapped = fetch_bars(sorted(plan["ticker"].unique()), "raw", "-", end)
    rows = []
    for i, r in plan.iterrows():
        n, k = spell_coverage(r.start_date, r.end_date, pd.DatetimeIndex(raw[i]["date"]), cal)
        m = raw[i].merge(unmapped[r.ticker], on="date", suffixes=("", "_t"))
        m = m[(m["date"] >= r.start_date) & (True if pd.isna(r.end_date) else m["date"] < r.end_date) & (m["volume_t"] > 0)]
        rows.append({**r[["ticker", "company", "start_date", "end_date"]], "security_id": ids.get(i), "days": n, "priced": k,
                     "compared": len(m), "same_close": ((m["close"] - m["close_t"]).abs() < 0.005).mean() if len(m) else None})
    spells = pd.DataFrame(rows)
    spells.to_csv(PROCESSED / "alpaca_spells.csv", index=False)

    y = []
    for year, c in cal.groupby(cal.year).items():
        cov = [spell_coverage(r.start_date, r.end_date, pd.DatetimeIndex(raw[i]["date"]), c) for i, r in plan.iterrows()]
        n, k = map(sum, zip(*cov))
        y.append((year, n, n - k, 100 * k / n))
    print(pd.DataFrame(y, columns=["year", "member_days", "missing", "coverage_%"]).round(3).to_string(index=False))
    print("\nspells", len(spells), "| securities", ids.nunique(), "| rows", len(panel))
    print("\nspells missing any day:\n", spells[spells.priced < spells.days].drop(columns=["security_id"]).to_string())
    print("\nspells whose close differs from what traded under the ticker:\n",
          spells[(spells.same_close < 0.999) | (spells.compared < 0.98 * spells.days)].drop(columns=["security_id"]).to_string())
    print("\nduplicate security-days:", panel.duplicated(["security_id", "date"]).sum(),
          "| two securities for one ticker-day:", panel[panel.in_index].duplicated(["ticker", "date"]).sum(),
          "| missing adjusted close:", panel.adj_close.isna().sum(),
          "| low>high:", (panel.low > panel.high).sum(), "| close outside range:",
          ((panel.close > panel.high + .005) | (panel.close < panel.low - .005)).sum())

    # Kept apart so that ordinary research code cannot load the holdout by accident
    panel[panel.date < HOLDOUT_START].to_parquet(PROCESSED / "prices_development.parquet", index=False)
    panel.to_parquet(PROCESSED / "prices_including_holdout_SEALED.parquet", index=False)
    d = panel[panel.date < HOLDOUT_START].copy()
    d["move"] = d["ret"]
    big = d[d.in_index & (d.move.abs() > 0.35)]
    print("\ndevelopment returns over 35%:\n", big[["ticker", "date", "close", "adj_close", "move", "volume"]].to_string())


if __name__ == "__main__":
    main(sys.argv[1])
