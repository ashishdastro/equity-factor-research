"""Daily bars from Yahoo's unofficial chart endpoint. Prototype source: current symbols only."""
import time

import pandas as pd
import requests

URL = "https://query1.finance.yahoo.com/v8/finance/chart/{}"


def fetch(ticker: str, start: str = "1995-01-01", tries: int = 4) -> tuple[pd.DataFrame, dict]:
    """(bars, meta). Empty bars mean Yahoo has no such symbol; other failures raise."""
    params = {"period1": int(pd.Timestamp(start).timestamp()), "period2": int(time.time()),
              "interval": "1d", "events": "div,splits"}
    for k in range(tries):
        r = requests.get(URL.format(ticker.replace(".", "-")), params=params,
                         headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
        if r.status_code in (400, 404):
            return pd.DataFrame(), {}
        if r.ok:
            res = r.json()["chart"]["result"][0]
            if "timestamp" not in res:
                return pd.DataFrame(), res["meta"]
            q = res["indicators"]["quote"][0]
            ts = pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert("America/New_York")
            df = pd.DataFrame({"date": ts.tz_localize(None).normalize(),
                               **{c: q[c] for c in ("open", "high", "low", "close", "volume")},
                               "adj_close": res["indicators"]["adjclose"][0]["adjclose"]})
            return df.dropna(subset=["close"]).drop_duplicates("date"), res["meta"]
        time.sleep(2 ** k)
    raise RuntimeError(f"{ticker}: HTTP {r.status_code}")
