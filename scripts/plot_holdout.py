"""Development and holdout IC side by side, from saved tables."""
import matplotlib.pyplot as plt
import pandas as pd
from plot_factor_tests import BLUE, GRID, INK, LABEL, MUTED, OUT, title

from efr.config import ROOT

dev = pd.read_csv(ROOT / "results/factors/primary.csv", index_col=0)
new = pd.read_csv(ROOT / "results/holdout_corrected/primary.csv", index_col=0)
fig, ax = plt.subplots(figsize=(8, 3.7))
for i, k in enumerate(LABEL):
    for d, c, off, m, name in ((dev, "#8c8c8c", 0.16, "s", "Development, 2017 to 2023"), (new, BLUE, -0.16, "o", "Holdout, 2024 to 2026")):
        r = d.loc[k]
        ax.plot([r.ci_low, r.ci_high], [off - i] * 2, color=c, lw=2, solid_capstyle="round")
        ax.plot(r["mean"], off - i, m, ms=8, color=c, mec="white", mew=1.5, label=name if i == 0 else None)
        ax.annotate(f"{r['mean']:+.3f}", (r.ci_high, off - i), xytext=(6, 0), textcoords="offset points", va="center", fontsize=8.5)
ax.axvline(0, color=INK, lw=1, zorder=0)
ax.set_yticks([-i for i in range(3)], LABEL.values())
ax.tick_params(length=0)
ax.grid(axis="x", color=GRID, lw=0.8)
ax.set_axisbelow(True)
ax.spines["left"].set_visible(False)
ax.set_xlabel("Mean monthly rank correlation with next month's return (95% interval)", color=MUTED)
ax.legend(loc="lower left", bbox_to_anchor=(-0.02, 1.0), ncol=2, frameon=False, fontsize=9)
title(fig, "Unseen data gave the same answer", "Every interval includes zero in both periods.")
fig.subplots_adjust(left=0.16, right=0.95, top=0.75, bottom=0.15)
fig.savefig(OUT / "holdout.png", dpi=160)
