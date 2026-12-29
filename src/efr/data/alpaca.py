"""Daily bars from Alpaca (consolidated tape, 2016 on), including delisted companies.

Each index spell is requested "as of" the day before it ends, so a ticker resolves to the company that held it then.
Keys come from APCA_API_KEY_ID and APCA_API_SECRET_KEY, or from a proxy that adds the headers.
"""
import os
import threading
import time
from pathlib import Path

import pandas as pd
import requests

from ..config import RAW, REFERENCE

BASE = "https://data.alpaca.markets"
FIRST_DAY = pd.Timestamp("2016-01-01")
RENAME = {"o": "open", "h": "high", "l": "low", "c": "close", "v": "volume", "vw": "vwap", "n": "trades"}
_lock, _last = threading.Lock(), [0.0]


def _get(path: str, params: dict, tries: int = 6) -> dict:
    env = {"APCA-API-KEY-ID": "APCA_API_KEY_ID", "APCA-API-SECRET-KEY": "APCA_API_SECRET_KEY"}
    headers = {h: os.environ[v] for h, v in env.items() if v in os.environ}
    for k in range(tries):
        with _lock:                                    # free plan: 200 requests a minute
            time.sleep(max(0.0, 0.31 - (time.monotonic() - _last[0])))
            _last[0] = time.monotonic()
        try:
            r = requests.get(BASE + path, params=params, headers=headers, timeout=60)
        except requests.RequestException:
            time.sleep(2 ** k)
            continue
        if r.ok:
            return r.json()
        if r.status_code != 429 and r.status_code < 500:
            raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
        time.sleep(5 * (k + 1))
    raise RuntimeError(f"{path}: no answer after {tries} tries")


def _pages(path: str, params: dict, key: str) -> list[dict]:
    out, token = [], None
    while True:
        page = _get(path, params | ({"page_token": token} if token else {}))
        out.append(page.get(key) or {})
        token = page.get("next_page_token")
        if not token:
            return out


def fetch_bars(symbols: list[str], adjustment: str, asof: str, end: str, cache: Path = RAW / "alpaca") -> dict[str, pd.DataFrame]:
    """{symbol: bars} from 2016 to `end`. asof "" means today, "-" means no symbol mapping."""
    cache.mkdir(parents=True, exist_ok=True)
    out = {}
    for s in symbols:
        f = cache / f"{adjustment}_{asof or 'today'}_{end}_{s}.parquet"
        if f.exists():
            out[s] = pd.read_parquet(f)
    todo = [s for s in symbols if s not in out]
    # A symbol can be dropped from a batch when two symbols lead to one security, so ask again alone.
    for batch in ([todo] if todo else []) + [[s] for s in todo]:
        batch = [s for s in batch if s not in out or (len(batch) == 1 and out[s].empty and len(todo) > 1)]
        if not batch:
            continue
        q = {"symbols": ",".join(batch), "timeframe": "1Day", "start": f"{FIRST_DAY:%Y-%m-%d}", "end": end,
             "adjustment": adjustment, "feed": "sip", "limit": 10000}
        got: dict[str, list] = {}
        for page in _pages("/v2/stocks/bars", q | ({"asof": asof} if asof else {}), "bars"):
            for s, b in page.items():
                got.setdefault(s, []).extend(b)
        for s in batch:
            df = pd.DataFrame(got.get(s, []), columns=["t", *RENAME]).rename(columns=RENAME)
            df.insert(0, "date", pd.to_datetime(df.pop("t").astype(str).str[:10]))
            df[list(RENAME.values())] = df[list(RENAME.values())].astype(float)
            out[s] = df
    for s in todo:
        out[s].to_parquet(cache / f"{adjustment}_{asof or 'today'}_{end}_{s}.parquet")
    return out


def request_plan(intervals: pd.DataFrame, overrides: Path = REFERENCE / "alpaca_overrides.csv") -> pd.DataFrame:
    """One row per spell overlapping 2016 on, with the symbol and as-of date to request."""
    iv = intervals[intervals["end_date"].isna() | (intervals["end_date"] > FIRST_DAY)]
    asof = (iv["end_date"] - pd.Timedelta(days=1)).dt.strftime("%Y-%m-%d").fillna("")
    iv = iv.assign(symbol=iv["ticker"], asof=asof, note="")
    o = pd.read_csv(overrides, keep_default_na=False)
    o["start_date"], o["end_date"] = pd.to_datetime(o["start_date"]), pd.to_datetime(o["end_date"].replace("", None))
    # Replace only the spells an override really overlaps
    hit = [any(r.ticker == t and s < (r.end_date if pd.notna(r.end_date) else pd.Timestamp.max)
               and (pd.isna(e) or e > r.start_date) for r in o.itertuples())
           for t, s, e in zip(iv["ticker"], iv["start_date"], iv["end_date"])]
    plan = pd.concat([iv[~pd.Series(hit, index=iv.index)], o])
    return plan.sort_values(["ticker", "start_date"]).reset_index(drop=True)


def clean(bars: pd.DataFrame, start, end, exact: bool, gap_days: int = 30) -> pd.DataFrame:
    """Drop bars without trades, and stretches (split at long gaps) that do not overlap the spell.

    exact keeps only the spell's own days, for symbols fetched without mapping.
    """
    b = bars[bars["volume"] > 0].sort_values("date").drop_duplicates("date")
    inside = (b["date"] >= start) & (True if pd.isna(end) else b["date"] < end)
    if exact:
        return b[inside].reset_index(drop=True)
    stretch = (b["date"].diff().dt.days > gap_days).cumsum()
    return b[inside.groupby(stretch).transform("any")].reset_index(drop=True)


