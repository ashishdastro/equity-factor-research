"""Compare index additions and removals since 2016 with Wikipedia's change log, and today's members with its list.

Not fully independent: the membership source uses Wikipedia as a starting point from 2019 on.
Usage: python scripts/check_membership_wikipedia.py LIST.html HISTORY.html  (saved copies of the two pages)
"""
import sys

import pandas as pd

from efr.data.membership import load_intervals, load_renames, members_on

START = pd.Timestamp("2016-01-01")


def main(list_html, history_html):
    iv, rn = load_intervals(), load_renames()
    wl = next(t for t in pd.read_html(list_html, keep_default_na=False) if "GICS Sector" in t)
    now, ours = set(wl["Symbol"]), members_on(iv, pd.Timestamp.today().normalize())
    print("current members: wikipedia", len(now), "ours", len(ours), "differences", sorted(now ^ ours))

    h = next(t for t in pd.read_html(history_html, keep_default_na=False) if t.shape[1] == 7)
    h.columns = ["date", "added", "a_name", "removed", "r_name", "reason", "refs"]
    h["date"] = pd.to_datetime(h["date"], errors="coerce")
    h = h[h["date"] >= START]
    renamed = {(d, t) for d, o, n in rn.itertuples(index=False) for t in (o, n)}
    for col, ours_col in (("added", "start_date"), ("removed", "end_date")):
        w = {(d, t.strip()) for d, t in zip(h["date"], h[col]) if t.strip()}
        o = {(d, t) for t, d in zip(iv["ticker"], iv[ours_col]) if pd.notna(d) and d >= START and (d, t) not in renamed}
        near = {(d, t) for d, t in w - o if any(t == t2 and abs((d - d2).days) <= 7 for d2, t2 in o)}
        f = lambda s: sorted((str(d.date()), t) for d, t in s)
        print(f"{col}: wikipedia {len(w)}, exact match {len(w & o)}, within 7 days {len(near)}")
        print("  no match in ours:", f(w - o - near))
        print("  within 7 days:", f(near))


if __name__ == "__main__":
    main(*sys.argv[1:3])
