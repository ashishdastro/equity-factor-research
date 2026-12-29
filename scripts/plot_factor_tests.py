"""Charts for docs/factor_results.md, from the tables in results/factors."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from efr.config import ROOT

T, OUT = ROOT / "results" / "factors", ROOT / "docs" / "figures"
INK, MUTED, GRID, AXIS, BLUE, SOFT = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#257de0", "#84b9f3"
LABEL = {"momentum": "Momentum", "low_volatility": "Low volatility", "reversal": "Reversal"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.edgecolor": AXIS,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False})


def title(fig, head, sub):
    fig.text(0.02, 0.965, head, fontsize=13, fontweight="bold", va="top")
    fig.text(0.02, 0.895, sub, fontsize=9.5, color=MUTED, va="top")


def ic_chart():
    p, s = (pd.read_csv(T / f"{n}.csv", index_col=0) for n in ("primary", "secondary"))
    fig, ax = plt.subplots(figsize=(8, 4.6))
    y, ticks = 0, []
    for k, name in LABEL.items():
        for what, r, c in (("next month", p.loc[k], BLUE), ("beta-adjusted", s.loc[f"beta-adjusted IC: {k}"], SOFT),
                           ("one-day delay", s.loc[f"one-day-lag IC: {k}"], SOFT)):
            ax.plot([r.ci_low, r.ci_high], [y, y], color=c, lw=2, solid_capstyle="round")
            ax.plot(r["mean"], y, "o", ms=8, color=c, mec="white", mew=1.5)
            ax.annotate(f"{r['mean']:+.3f}", (r["mean"], y), xytext=(0, 7), textcoords="offset points", ha="center", fontsize=8.5,
                        bbox={"fc": "white", "ec": "none", "pad": 0.8}, zorder=4)
            ticks.append((y, f"{name}, {what}"))
            y -= 1
        y -= 0.6
    ax.axvline(0, color=INK, lw=1)
    ax.set_yticks([a for a, _ in ticks], [b for _, b in ticks])
    ax.tick_params(length=0)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Mean monthly rank correlation with later return (95% interval)", color=MUTED)
    title(fig, "No signal can be told apart from zero", "S&P 500 members, 83 months, 2017 to 2023. Dark blue: the three primary tests.")
    fig.subplots_adjust(left=0.27, right=0.97, top=0.82, bottom=0.13)
    fig.savefig(OUT / "ic_estimates.png", dpi=160)


def decile_chart():
    d = pd.read_csv(T / "decile_mean_monthly.csv", index_col=0) * 100
    fig, axes = plt.subplots(1, 3, figsize=(9, 3.9), sharey=True)
    for ax, (k, name) in zip(axes, LABEL.items()):
        ax.bar(range(1, 11), d.loc[k], width=0.78, color=BLUE)
        ax.set_title(name, fontsize=10.5, loc="left", color=INK)
        ax.set_xticks([1, 10], ["1\nweak", "10\nstrong"])
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        ax.spines["left"].set_visible(False)
        ax.tick_params(length=0)
    axes[0].set_ylabel("Average return per month, %", color=MUTED)
    title(fig, "Returns do not rise steadily from weakest to strongest", "Equal-weighted deciles by signal strength, before trading costs, 2017 to 2023")
    fig.subplots_adjust(left=0.08, right=0.98, top=0.74, bottom=0.14, wspace=0.1)
    fig.savefig(OUT / "decile_returns.png", dpi=160)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    ic_chart()
    decile_chart()
