"""Charts for docs/robustness_results.md, from the tables in results/robustness."""
import matplotlib.pyplot as plt
import pandas as pd
from plot_factor_tests import AXIS, BLUE, GRID, INK, MUTED, OUT, title

from efr.config import ROOT

T = ROOT / "results" / "robustness"
LABEL = {"momentum": "Momentum", "low_volatility": "Low volatility", "reversal": "Reversal", "combination": "Combination"}
ORANGE = "#f47230"


def clean(ax):
    ax.tick_params(length=0)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.axvline(0, color=INK, lw=1, zorder=0)


def regimes():
    r = pd.read_csv(T / "regimes.csv", index_col=0)
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 3.8), sharey=True, sharex=True)
    for ax, (s, on, off) in zip(axes, (("high volatility", "Volatile", "Calm"), ("uptrend", "Rising", "Falling"))):
        for i, k in enumerate(LABEL):
            x = r.loc[f"{k}: {s}"]
            ax.plot([x.mean_true, x.mean_false], [-i, -i], color=AXIS, lw=2, zorder=1)
            ax.plot(x.mean_true, -i, "o", ms=9, color=ORANGE, mec="white", label=on if i == 0 else None)
            ax.plot(x.mean_false, -i, "s", ms=8, color=BLUE, mec="white", label=off if i == 0 else None)
        clean(ax)
        n = int(r.iloc[0].months)
        t = int(r.loc[f"momentum: {s}"].months_true)
        ax.set_title(f"{on} market ({t} months) or {off.lower()} ({n - t})", fontsize=10, loc="left", color=INK, pad=24)
        ax.legend(loc="lower left", bbox_to_anchor=(-0.02, 0.99), ncol=2, frameon=False, fontsize=9, handletextpad=0.2)
        ax.set_xlabel("Mean rank correlation (IC)", color=MUTED)
    axes[0].set_yticks([-i for i in range(4)], LABEL.values())
    axes[0].set_xticks([-0.05, 0, 0.05, 0.10])
    title(fig, "Reversal did best in stressed markets, momentum in calm ones", "Suggestive only: no difference survives correction for the 31 checks. 2017 to 2023.")
    fig.subplots_adjust(left=0.13, right=0.98, top=0.70, bottom=0.13, wspace=0.08)
    fig.savefig(OUT / "regimes.png", dpi=160)


def walk_forward():
    d = pd.read_csv(T / "walk_forward_ic.csv", index_col=0)
    names = {"equal weights (comparison)": "Equal weights, no fitting", "IC-weighted": "Weight by past IC", "ridge": "Ridge regression", "pick the winner": "Pick the past winner"}
    fig, ax = plt.subplots(figsize=(7.6, 3.5))
    for i, (k, n) in enumerate(names.items()):
        m = d[k].mean()
        ax.barh(-i, m, height=0.55, color=AXIS if i == 0 else BLUE)
        ax.annotate(f"{m:+.3f}", (m, -i), xytext=(-5, 0), textcoords="offset points", ha="right", va="center", fontsize=9)
    clean(ax)
    ax.set_yticks([-i for i in range(4)], names.values())
    ax.set_xlim(-0.052, 0.004)
    ax.set_xlabel("Mean rank correlation in the month after fitting", color=MUTED)
    title(fig, "Learning from past results made predictions worse", f"Walk-forward, {len(d)} months, 2019 to 2023. No value differs significantly from zero.")
    fig.subplots_adjust(left=0.27, right=0.97, top=0.79, bottom=0.17)
    fig.savefig(OUT / "walk_forward.png", dpi=160)


if __name__ == "__main__":
    regimes()
    walk_forward()
