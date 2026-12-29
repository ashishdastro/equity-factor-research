"""Returns earned after the signal date, including what happens when a stock stops trading."""
import pandas as pd


def forward_return(ret: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp, exits: pd.DataFrame) -> pd.Series:
    """Compound return after `start` up to `end`, for stocks priced on `start`.

    exits: index security_id, columns last_date and final_return. A stock that stops trading inside the window earns its
    final_return after its last close, then sits in cash.
    """
    w = ret[(ret.index > start) & (ret.index <= end)]
    growth = (1 + w.fillna(0)).prod()
    e = exits[(exits["last_date"] >= start) & (exits["last_date"] < end)]
    e = e[e.index.isin(growth.index)]
    growth.loc[e.index] *= 1 + e["final_return"]
    return (growth - 1).where(ret.loc[start].notna())
