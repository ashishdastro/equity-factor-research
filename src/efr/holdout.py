"""Keeps holdout data out of development code, and records every time it is opened."""
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .config import HOLDOUT_START, ROOT

LOG = ROOT / "docs" / "holdout_access.log"


def development_only(df: pd.DataFrame, date_col: str = "date") -> pd.DataFrame:
    """Rows strictly before the holdout."""
    return df[pd.to_datetime(df[date_col]) < HOLDOUT_START].copy()


def open_holdout(df: pd.DataFrame, reason: str, date_col: str = "date", log: Path = LOG) -> pd.DataFrame:
    """Rows in the holdout. Each call is logged, so repeated peeking is visible in git."""
    if not reason.strip():
        raise ValueError("Opening the holdout needs a written reason.")
    with open(log, "a") as f:
        f.write(f"{datetime.now(timezone.utc).isoformat()}\t{reason.strip()}\n")
    return df[pd.to_datetime(df[date_col]) >= HOLDOUT_START].copy()
