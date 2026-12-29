"""How much of the point-in-time universe a price source really covers."""
import re

import numpy as np
import pandas as pd

GENERIC = {"inc", "corp", "corporation", "company", "co", "the", "plc", "ltd", "limited", "group", "holdings",
           "holding", "class", "common", "stock", "and", "of", "international", "new", "industries", "a", "b", "c", "trust"}


def _words(name: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", name.lower().replace("'", ""))) - GENERIC


def names_agree(a: str, b: str) -> bool:
    """Loose check that two company names share a distinctive word or its first five letters."""
    x, y = _words(a), _words(b)
    return any(p == q or (min(len(p), len(q)) >= 5 and p[:5] == q[:5]) for p in x for q in y)


def spell_coverage(start, end, dates: pd.DatetimeIndex, calendar: pd.DatetimeIndex) -> tuple[int, int]:
    """(member trading days, member trading days with a price)."""
    end = pd.Timestamp.max if pd.isna(end) else end
    days = calendar[(calendar >= start) & (calendar < end)]
    return len(days), int(np.isin(days.values, dates.values).sum())


def yearly_coverage(spells: pd.DataFrame, price_dates: dict[str, pd.DatetimeIndex],
                    calendar: pd.DatetimeIndex) -> pd.DataFrame:
    """Share of member-days with a price, by year. spells: start_date, end_date, symbol, usable."""
    rows = []
    for year, cal in calendar.groupby(calendar.year).items():
        total = have = 0
        for s in spells.itertuples():
            d = price_dates.get(s.symbol) if s.usable else None
            n, k = spell_coverage(s.start_date, s.end_date, d if d is not None else pd.DatetimeIndex([]), cal)
            total, have = total + n, have + k
        rows.append((year, total, have, have / total if total else np.nan))
    return pd.DataFrame(rows, columns=["year", "member_days", "priced_days", "coverage"])
