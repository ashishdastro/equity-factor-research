"""Chart for docs/long_history_results.md, from results/long_history."""
import matplotlib.pyplot as plt
import pandas as pd
from plot_factor_tests import BLUE, GRID, INK, LABEL, MUTED, OUT, title

from efr.config import ROOT

s = pd.read_csv(ROOT / "results/long_history/french_spreads.csv", index_col=0)
s.index = pd.PeriodIndex(s.index, freq="M").to_timestamp()
s = s["1963-07":]
PUBLISHED = {"momentum": "1993-03", "reversal": "1990-07", "low_volatility": "2006-02"}
fig, axes = plt.subplots(1, 3, figsize=(9.6, 4), sharey=True)
for ax, (k, name) in zip(axes, LABEL.items()):
    total = s[k].cumsum() * 100
    ax.plot(total[:"2017-01"], color="#888888", lw=1.6)
    ax.plot(total["2017-01":], color=BLUE, lw=2)
    ax.axvline(pd.Timestamp(PUBLISHED[k]), color=MUTED, lw=1, ls=":")
    ax.axhline(0, color=INK, lw=0.8)
    ax.set_title(name, loc="left", fontsize=10.5)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.set_xticks(pd.to_datetime(["1970", "1990", "2010"]), ["1970", "1990", "2010"])
axes[0].set_ylabel("Running total of monthly spreads, %", color=MUTED)
title(fig, "Momentum paid over six decades, but unevenly", "Largest US stocks, top fifth minus bottom fifth, before costs. Blue: our own sample period. Dotted: main publication.")
fig.subplots_adjust(left=0.08, right=0.98, top=0.77, bottom=0.09, wspace=0.08)
fig.savefig(OUT / "long_history.png", dpi=160)
