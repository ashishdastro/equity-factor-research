"""Turn per-spell downloads into one panel keyed by a company id that survives ticker changes."""
import pandas as pd

from .alpaca import clean, fetch_bars


def load_spells(plan: pd.DataFrame, adjustment: str, end: str) -> dict[int, pd.DataFrame]:
    out = {}
    for asof, g in plan.groupby("asof"):
        got = fetch_bars(sorted(g["symbol"].unique()), adjustment, asof, end)
        for i, r in g.iterrows():
            out[i] = clean(got[r["symbol"]], r["start_date"], r["end_date"], exact=asof == "-")
    return out


def assign_ids(plan: pd.DataFrame, bars: dict[int, pd.DataFrame]) -> pd.Series:
    """Spells with an identical price history are the same security."""
    key = {i: (tuple(b["date"]), tuple(b["close"].round(4))) for i, b in bars.items() if len(b)}
    first, ids = {}, {}
    for i in plan.sort_values("start_date").index:
        if i in key:
            ids[i] = first.setdefault(key[i], f"{plan.at[i, 'ticker']}_{bars[i]['date'].iloc[0]:%Y%m%d}_{i}")
    return pd.Series(ids, name="security_id")


def build_panel(plan, ids, raw, adj) -> pd.DataFrame:
    """One row per security and day: raw and adjusted close, volume, ticker of the day, in_index."""
    parts = []
    for sid, idx in ids.groupby(ids).groups.items():
        r, a = raw[idx[0]], adj[idx[0]][["date", "close"]].rename(columns={"close": "adj_close"})
        b = r.merge(a, on="date", how="left", validate="one_to_one")
        b["security_id"], b["in_index"], b["ticker"] = sid, False, None
        for i in idx:
            s, e = plan.at[i, "start_date"], plan.at[i, "end_date"]
            live = (b["date"] >= s) & (True if pd.isna(e) else b["date"] < e)
            b.loc[live, "in_index"], b.loc[live, "ticker"] = True, plan.at[i, "ticker"]
        parts.append(b)
    p = pd.concat(parts, ignore_index=True)
    return p.sort_values(["security_id", "date"]).reset_index(drop=True)


def corrected_returns(panel: pd.DataFrame, events: pd.DataFrame, children: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Add `ret`, the daily total return, and join histories that a ticker change split in two.

    The default is the change in the vendor's adjusted close. On an event day the return is instead
    (shares * close + sum(ratio * child close) + cash) / previous raw close - 1, from raw prices only.
    Returns the panel and a log comparing both numbers.
    """
    p = panel.copy()
    # Keep the last index ticker on days after a spell, because a holder still owns the stock then
    label = p.groupby("security_id")["ticker"].transform(lambda s: s.ffill())
    log = []
    for e in events.sort_values("date").itertuples():
        day = p["date"] == e.date
        new = p.index[day & (label == e.new_ticker)]
        old = p.index[(label == e.old_ticker) & (p["date"] < e.date) & (p["date"] >= e.date - pd.Timedelta(days=7))]
        if len(new) != 1 or len(old) == 0:
            log.append((e.date, e.old_ticker, e.new_ticker, None, None, "not found"))
            continue
        value, missing = e.shares * p.at[new[0], "close"] + e.cash, False
        for part in filter(None, str(e.children).split(";")):
            t, ratio = part.split(":")
            c = children[t]
            c = c.loc[c["date"] == e.date, "close"]
            missing |= c.empty
            value += 0 if c.empty else float(ratio) * c.iloc[0]
        if missing:
            log.append((e.date, e.old_ticker, e.new_ticker, None, None, "no child price"))
            continue
        a, b = p.at[old[-1], "security_id"], p.at[new[0], "security_id"]
        prev = p.at[old[-1], "close"]
        if a != b:
            p = p[~((p["security_id"] == b) & (p["date"] < e.date)) & ~((p["security_id"] == a) & (p["date"] >= e.date))]
            label = label.loc[p.index]
            p.loc[p["security_id"] == b, "security_id"] = a
        log.append((e.date, e.old_ticker, e.new_ticker, value / prev - 1, new[0], "linked" if a != b else "same id"))
    p["ret"] = p.sort_values(["security_id", "date"]).groupby("security_id")["adj_close"].pct_change(fill_method=None)
    out = pd.DataFrame(log, columns=["date", "old", "new", "ret", "row", "status"])
    done = out[out["ret"].notna()]
    out["vendor_ret"] = [p["ret"].get(r) if r is not None else None for r in out["row"]]
    p.loc[done["row"].astype(int), "ret"] = done["ret"].to_numpy()
    return p.sort_values(["security_id", "date"]).reset_index(drop=True), out.drop(columns="row")


def use_second_source(panel: pd.DataFrame, other: pd.DataFrame, reviewed: set, limit: float = 0.005) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Replace `ret` where a second vendor's return for the same company differs by more than `limit`.

    other: ticker, date, other_ret. reviewed: (ticker, date) pairs already settled by hand, which are left alone.
    """
    p = panel.merge(other, on=["ticker", "date"], how="left", validate="many_to_one")
    swap = ((p["ret"] - p["other_ret"]).abs() > limit) & ~pd.Series(list(zip(p["ticker"], p["date"])), index=p.index).isin(reviewed)
    log = p.loc[swap, ["date", "ticker", "ret", "other_ret"]].rename(columns={"ret": "before", "other_ret": "after"})
    p.loc[swap, "ret"] = p.loc[swap, "other_ret"]
    return p.drop(columns="other_ret"), log.reset_index(drop=True)
