"""Study-wide decisions. The holdout was fixed before any signal was computed."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = ROOT / "data" / "reference"
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"

# First sealed day. Returns on or after it are never used in development.
HOLDOUT_START = pd.Timestamp("2024-01-01")
