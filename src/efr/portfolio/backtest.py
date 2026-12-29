"""Daily backtest. Positions are money amounts, so weights drift and costs come out of the fund's value."""
import numpy as np
import pandas as pd

from .costs import CostModel


def run(targets: dict[pd.Timestamp, pd.Series], ret: pd.DataFrame, exits: pd.DataFrame, costs: CostModel) -> pd.DataFrame:
    """targets: weights to reach at the close of each trade date. ret: daily total returns, dates by securities.

    Returns one row per day after the first trade: net and gross return, value traded and cost (as shares of fund value).
    A stock that stops trading earns its final_return on the next day, and the proceeds stay in cash until the next rebalance.
    """
    cols = ret.columns
    where = {c: i for i, c in enumerate(cols)}
    r = ret.to_numpy()
    done = np.full(len(cols), len(ret) + 1)
    last = np.zeros(len(cols))
    for e in exits.itertuples():
        if e.Index in where:
            done[where[e.Index]] = ret.index.get_loc(e.last_date)
            last[where[e.Index]] = e.final_return
    when = {ret.index.get_loc(d): w for d, w in targets.items()}
    pos, value, rows = np.zeros(len(cols)), 1.0, []
    for i in range(min(when), len(ret)):
        day = np.nan_to_num(r[i])
        gone = done == i - 1
        day[gone] = last[gone]
        start = value
        pnl = pos @ day
        borrow = costs.borrowing(-pos[pos < 0].sum())
        pos = pos * (1 + day)
        pos[gone] = 0.0
        value += pnl - borrow
        traded = fee = 0.0
        if i in when:
            w = when[i]
            idx = np.array([where[c] for c in w.index])
            live = ~np.isnan(r[i, idx])
            goal = np.zeros(len(cols))
            for side in (w.to_numpy() > 0, w.to_numpy() < 0):       # untradable names: spread over the rest of their side
                if (side & live).any():
                    k = side & live
                    goal[idx[k]] = w.to_numpy()[k] * w.to_numpy()[side].sum() / w.to_numpy()[k].sum()
            goal *= value
            traded = np.abs(goal - pos).sum()
            fee = costs.trading(traded)
            value -= fee
            pos = goal
        if value <= 0:
            raise RuntimeError("fund value reached zero")
        if i > min(when):
            rows.append((ret.index[i], value / start - 1, pnl / start, traded / start, (fee + borrow) / start))
        else:
            value = 1.0                                             # the first purchase is charged on the next line's day
            first = (traded, fee)
    out = pd.DataFrame(rows, columns=["date", "net", "gross", "traded", "cost"]).set_index("date")
    out.iloc[0, out.columns.get_indexer(["net", "traded", "cost"])] += [-first[1], first[0], first[1]]
    return out
