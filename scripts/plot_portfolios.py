"""Charts for docs/portfolio_results.md, from the tables in results/portfolios."""
import matplotlib.pyplot as plt
import pandas as pd
from plot_factor_tests import AXIS, BLUE, GRID, INK, MUTED, OUT, title

from efr.config import ROOT

T = ROOT / "results" / "portfolios"
LABEL = {"momentum": "Momentum", "low_volatility": "Low volatility", "reversal": "Reversal", "combination": "Combination"}
GREY = "#8c8c8c"


def growth():
    d = (1 + pd.read_csv(T / "daily_net_returns.csv", index_col=0, parse_dates=True)).cumprod()
    fig, axes = plt.subplots(1, 4, figsize=(11, 3.9), sharey=True)
    u = d["universe | long_only | equal"]
    for ax, (k, name) in zip(axes, LABEL.items()):
        s = d[f"{k} | long_only | equal"]
        ax.plot(u, color=GREY, lw=1.6, label="All members, equal weight")
        ax.plot(s, color=BLUE, lw=1.8, label="Top decile")
        ax.set_title(f"{name}: \\${s.iloc[-1]:.2f}", fontsize=10.5, loc="left", color=INK)
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_xticks(pd.to_datetime(["2018", "2020", "2022", "2024"]), ["2018", "2020", "2022", "2024"])
        ax.tick_params(length=0)
        ax.spines["left"].set_visible(False)
    axes[0].set_ylabel("Value of $1 invested", color=MUTED)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h[::-1], l[::-1], loc="upper right", bbox_to_anchor=(0.99, 0.99), frameon=False, ncol=2, fontsize=9)
    title(fig, "No top decile beat simply holding every member", f"Long-only, after costs, February 2017 to December 2023. All members ended at \\${u.iloc[-1]:.2f}.")
    fig.subplots_adjust(left=0.055, right=0.985, top=0.75, bottom=0.09, wspace=0.08)
    fig.savefig(OUT / "long_only_growth.png", dpi=160)


def costs():
    s = pd.read_csv(T / "cost_sensitivity_annual.csv", index_col=0) * 100
    fig, ax = plt.subplots(figsize=(8.6, 4.8))
    y, ticks = 0, []
    names = LABEL | {"reversal_weekly": "Weekly reversal"}
    for side, text in (("long_only", "long-only vs all members"), ("long_short", "long-short")):
        for k, name in names.items():
            r = s.loc[f"{k} | {side} | equal"]
            ax.plot([r["base"], r["0 bps"]], [y, y], color=AXIS, lw=2, zorder=1)
            ax.plot(r["0 bps"], y, "o", ms=8, mfc="white", mec=BLUE, mew=1.8, label="No trading cost" if y == 0 else None)
            ax.plot(r["base"], y, "o", ms=8, color=BLUE, label="Base cost, 0.10% per trade" if y == 0 else None)
            ticks.append((y, f"{name}, {text}"))
            y -= 1
        y -= 0.6
    ax.axvline(0, color=INK, lw=1, zorder=0)
    ax.set_yticks([a for a, _ in ticks], [b for _, b in ticks])
    ax.tick_params(length=0)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Average return, % a year", color=MUTED)
    ax.legend(loc="lower right", bbox_to_anchor=(1, 1.0), ncol=2, frameon=False, fontsize=9)
    title(fig, "Trading costs erase the only positive results", "Equal-weighted portfolios, 2017 to 2023. Long-short also pays 0.5% a year to borrow in both cases.")
    fig.subplots_adjust(left=0.37, right=0.97, top=0.80, bottom=0.12)
    fig.savefig(OUT / "cost_effect.png", dpi=160)


if __name__ == "__main__":
    growth()
    costs()
