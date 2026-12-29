"""Point-in-time S&P 500 membership.

Intervals are half-open: a ticker is a member on D when start_date <= D < end_date.
Tickers are the ones that traded on the day, so a ticker alone does not identify a company.
"""
from pathlib import Path

import pandas as pd

from ..config import REFERENCE


def load_intervals(path: Path = REFERENCE / "sp500_ticker_intervals.csv") -> pd.DataFrame:
    # keep_default_na: a ticker such as "NA" must stay a string
    df = pd.read_csv(path, keep_default_na=False)
    df["start_date"] = pd.to_datetime(df["start_date"])
    df["end_date"] = pd.to_datetime(df["end_date"].replace("", None))
    bad = df["end_date"].notna() & (df["end_date"] <= df["start_date"])
    if bad.any():
        raise ValueError(f"{bad.sum()} intervals end before they start")
    return df


def members_on(intervals: pd.DataFrame, date) -> set[str]:
    d = pd.Timestamp(date)
    live = (intervals["start_date"] <= d) & (intervals["end_date"].isna() | (intervals["end_date"] > d))
    return set(intervals.loc[live, "ticker"])


def load_renames(path: Path = REFERENCE / "sp500_changes.csv") -> pd.DataFrame:
    """One row per ticker change while in the index: date, old, new."""
    c = pd.read_csv(path, keep_default_na=False)
    r = c[(c["reason"] == "rename") & (c["action"] == "remove")]
    out = r[["date", "ticker", "related"]].rename(columns={"ticker": "old", "related": "new"})
    out["date"] = pd.to_datetime(out["date"])
    return out[out["new"] != ""].sort_values("date").reset_index(drop=True)


def latest_ticker(ticker: str, end_date, renames: pd.DataFrame) -> str:
    """Follow renames forward from the day an interval ended.

    Only a rename dated exactly at the end of the spell is followed, so an old company
    is never linked to a later company that reused its symbol.
    """
    seen = {ticker}
    while pd.notna(end_date):
        hit = renames[(renames["old"] == ticker) & (renames["date"] == end_date)]
        if hit.empty:
            break
        ticker = hit["new"].iloc[0]
        if ticker in seen:
            break
        seen.add(ticker)
        later = renames[(renames["old"] == ticker) & (renames["date"] > end_date)]
        end_date = later["date"].min() if len(later) else pd.NaT
    return ticker
