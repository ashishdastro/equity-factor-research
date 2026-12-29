import pandas as pd
import pytest

from efr.config import REFERENCE
from efr.data.membership import latest_ticker, load_intervals, load_renames, members_on

IV = load_intervals()
RN = load_renames()


def test_half_open_interval():
    iv = pd.DataFrame({"ticker": ["X"], "start_date": [pd.Timestamp("2020-01-02")], "end_date": [pd.Timestamp("2020-02-03")]})
    assert members_on(iv, "2020-01-02") == {"X"}
    assert members_on(iv, "2020-02-02") == {"X"}
    assert members_on(iv, "2020-02-03") == set()


def test_matches_snapshot_file_on_every_change_date():
    snap = pd.read_csv(REFERENCE / "sp500_historical_components.csv", keep_default_na=False)
    wrong = [d for d, t in zip(snap["date"], snap["tickers"]) if members_on(IV, d) != set(t.split(","))]
    assert wrong == []


@pytest.mark.parametrize("ticker,date,member", [
    ("LEH", "2008-09-12", True), ("LEH", "2008-12-31", False),    # failed
    ("TSLA", "2020-12-18", False), ("TSLA", "2020-12-21", True),  # added late, after a large run-up
    ("SIVB", "2023-03-10", True), ("SIVB", "2023-04-03", False),
    ("FB", "2015-01-02", True), ("META", "2015-01-02", False),    # ticker of the day
])
def test_known_events(ticker, date, member):
    assert (ticker in members_on(IV, date)) is member


def test_rename_chain_and_symbol_reuse():
    fb = IV[IV.ticker == "FB"].iloc[-1]
    assert latest_ticker("FB", fb.end_date, RN) == "META"
    old_aal = IV[(IV.ticker == "AAL")].sort_values("start_date").iloc[0]   # Alexander & Alexander, not the airline
    assert latest_ticker("AAL", old_aal.end_date, RN) == "AAL"
