import pandas as pd
import pytest

from efr.config import HOLDOUT_START
from efr.data.audit import names_agree, spell_coverage, yearly_coverage
from efr.holdout import development_only, open_holdout


def test_names():
    assert names_agree("Apple Computer", "Apple Inc.")
    assert not names_agree("Alexander & Alexander Services", "American Airlines Group Inc.")


def test_missing_stock_lowers_coverage():
    cal = pd.bdate_range("2020-01-01", "2020-01-10")
    s = pd.DataFrame({"start_date": [cal[0]] * 2, "end_date": [pd.NaT] * 2, "symbol": ["A", "B"], "usable": [True, True]})
    assert yearly_coverage(s, {"A": cal}, cal)["coverage"].iloc[0] == 0.5
    assert spell_coverage(cal[2], cal[4], cal[:3], cal) == (2, 1)


def test_holdout_is_sealed_and_logged(tmp_path):
    df = pd.DataFrame({"date": [HOLDOUT_START - pd.Timedelta(days=1), HOLDOUT_START]})
    assert (development_only(df)["date"] < HOLDOUT_START).all() and len(development_only(df)) == 1
    log = tmp_path / "log"
    assert len(open_holdout(df, "final run", log=log)) == 1
    assert "final run" in log.read_text()
    with pytest.raises(ValueError):
        open_holdout(df, " ", log=log)
