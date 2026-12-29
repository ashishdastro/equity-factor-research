"""Build report/factor_research_report.pdf. Result figures are read from the tables in results/. Needs weasyprint."""
import pandas as pd
from weasyprint import HTML

from efr.config import ROOT

R = ROOT / "results"
rd = lambda p: pd.read_csv(R / f"{p}.csv", index_col=0)
fp, fs, dec = rd("factors/primary"), rd("factors/secondary"), rd("factors/ic_decay")
perf, pp, ps, cost, attr, sec = (rd(f"portfolios/{x}") for x in ("performance", "primary", "secondary", "cost_sensitivity_annual", "attribution", "sector_tilt"))
rt, reg, rc, wf, dt = (rd(f"robustness/{x}") for x in ("tests", "regimes", "reality_check", "walk_forward_ic", "design_turnover"))
hp, hs, hf = (rd(f"holdout_corrected/{x}") for x in ("primary", "secondary", "performance"))
chg, cor = rd("factors/top_decile_change")["share_replaced"], rd("factors/signal_correlation")
SIG = {"momentum": "Momentum", "low_volatility": "Low volatility", "reversal": "Reversal"}
ALL = SIG | {"combination": "Combination"}
minus = lambda s: s.replace("-", "\u2212")
pc = lambda x, d=1: minus(f"{100 * x:.{d}f}%")
spc = lambda x, d=2: minus(f"{100 * x:+.{d}f}%").replace("\u22120.0%", "0.0%")
n3 = lambda x: minus(f"{x:+.3f}")
n2 = lambda x: minus(f"{x:.2f}")
honeywell = (rd("holdout/primary")["mean"] - hp["mean"]).abs().max()
power = {k: 2.84 * abs(fp.loc[k, "mean"] / fp.loc[k, "t"]) for k in SIG}


def table(head, rows, caption):
    h = "".join(f"<th>{x}</th>" for x in head)
    b = "".join("<tr>" + "".join(f"<td>{x}</td>" for x in r) + "</tr>" for r in rows)
    return f"<table><caption>{caption}</caption><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>"


def fig(name, caption, width=100):
    return f'<figure><img src="docs/figures/{name}.png" alt="" style="width:{width}%"><figcaption>{caption}</figcaption></figure>'


t_ic = table(["Signal", "Development IC", "t", "Holm p", "Holdout IC", "t", "Holm p"],
             [[v, n3(fp["mean"][k]), n2(fp.t[k]), n2(fp.p_holm[k]), n3(hp["mean"][k]), n2(hp.t[k]), n2(hp.p_holm[k])] for k, v in SIG.items()],
             "Table 2. Primary tests: mean monthly rank correlation (IC) with the next month's return. Development has 83 months, the holdout 36.")


def port_rows(side):
    out = []
    for k, v in ALL.items():
        a, b = perf.loc[f"{k} | {side} | equal"], hf.loc[f"{k} | {side}"]
        t, u = pp.t[f"{k} | {side} | equal"], hs.t[f"{k} | {side}"]
        out.append([v, pc(a.annual_net), pc(a.annual_vol), pc(a.max_drawdown, 0), f"{a.annual_turnover:.1f}x", n2(a.beta), n2(t), pc(b.annual_net), n2(u)])
    return out


u, spy, hu = perf.loc["universe | long_only | equal"], perf.loc["SPY"], hf.loc["universe | long_only"]
t_port = table(["Portfolio", "Return", "Volatility", "Worst fall", "Turnover", "Beta", "t", "Holdout return", "Holdout t"],
               [["<b>Long-only</b>"] + [""] * 8, *port_rows("long_only"),
                ["<i>All members</i>", pc(u.annual_net), pc(u.annual_vol), pc(u.max_drawdown, 0), f"{u.annual_turnover:.1f}x", n2(u.beta), "", pc(hu.annual_net), ""],
                ["<i>SPY</i>", pc(spy.annual_net), pc(spy.annual_vol), pc(spy.max_drawdown, 0), "", n2(spy.beta), "", "17.7%", ""],
                ["<b>Long-short</b>"] + [""] * 8, *port_rows("long_short")],
               "Table 3. Equal-weighted top-decile portfolios after costs, per year. The t-statistics test the monthly gap to all members (long-only) or the "
               "monthly return (long-short). Columns are for 2017 to 2023 unless marked.")
g = lambda k, s: cost.loc[f"{k} | {s} | equal"]
t_cost = table(["Portfolio", "No trading cost", "5 bp", "10 bp (base)", "20 bp", "Break-even"],
               [[f"{n}, {'long-only gap' if s == 'long_only' else 'long-short'}", *(spc(g(k, s)[c], 1) for c in ("0 bps", "5 bps", "base", "20 bps")), f"{g(k, s).break_even_bps:.1f} bp"]
                for k, n in (("reversal", "Monthly reversal"), ("reversal_weekly", "Weekly reversal")) for s in ("long_only", "long_short")],
               "Table 4. Average yearly return at different trading costs per side, for the only signal that was ahead before trading costs. Long-only rows show the gap to all members. 1 bp = 0.01%.")
sig = lambda k, s, c: attr.loc[f"{k} | {s} | equal", c]

HTML_TEXT = f"""<html lang="en"><head><title>Do momentum, low volatility and reversal work in the S&amp;P 500?</title><style>
@page {{ size: Letter; margin: 21mm 20mm 19mm; @bottom-right {{ content: counter(page); font: 8.5pt Liberation Sans; color: #666 }}
  @bottom-left {{ content: "Three equity signals in the S&P 500, 2017 to 2026"; font: 8.5pt Liberation Sans; color: #666 }} }}
body {{ font: 10.3pt/1.45 Liberation Serif; color: #191919 }}
h1 {{ font: bold 20pt/1.2 Liberation Sans; margin: 0 0 4pt }}
h2 {{ font: bold 13pt/1.25 Liberation Sans; margin: 17pt 0 5pt; break-after: avoid }}
h3 {{ font: bold 10.5pt/1.3 Liberation Sans; margin: 11pt 0 3pt; break-after: avoid }}
p {{ margin: 0 0 7pt; orphans: 3; widows: 3 }} ul {{ margin: 0 0 8pt; padding-left: 16pt }} li {{ margin-bottom: 3.5pt }}
.by {{ font: 9.5pt Liberation Sans; color: #666; margin-bottom: 13pt }}
.box {{ background: #f3f7fd; padding: 10pt 13pt 5pt; margin-bottom: 9pt }}
table {{ border-collapse: collapse; width: 100%; margin: 8pt 0 12pt; font: 8.8pt/1.35 Liberation Sans; break-inside: avoid }}
caption {{ text-align: left; color: #444; padding-bottom: 5pt }}
th {{ text-align: right; border-bottom: 1pt solid #191919; padding: 3pt 5pt; vertical-align: bottom }} td {{ text-align: right; border-bottom: .4pt solid #ddd; padding: 3pt 5pt }}
th:first-child, td:first-child {{ text-align: left; padding-left: 0 }}
table.words td, table.words th {{ text-align: left }}
figure {{ margin: 8pt 0 12pt; break-inside: avoid; text-align: center }} figcaption {{ font: 8.8pt/1.35 Liberation Sans; color: #444; text-align: left; margin-top: 3pt }}
a {{ color: #1b64be; text-decoration: none }} .refs p {{ font-size: 9.2pt; margin-bottom: 3.5pt; padding-left: 14pt; text-indent: -14pt }}
</style></head><body>
<h1>Do momentum, low volatility and reversal work in the S&amp;P 500?</h1>
<div class="by">A preregistered test with delisted stocks, trading costs and a sealed holdout &nbsp;|&nbsp; 29 December 2026<br>
Code, data audit and full results: <a href="https://github.com/ashishdastro/equity-factor-research">github.com/ashishdastro/equity-factor-research</a></div>

<div class="box"><h3 style="margin-top:0">Summary</h3>
<p><b>None of the three signals reliably predicted returns, alone or combined, and no portfolio built on them reliably beat simply holding every
index member after costs.</b> This held in the 2017 to 2023 development period, across 31 robustness checks, and in a single test on unseen data from
2024 to 2026.</p>
<ul><li><b>Size of the effects.</b> Average monthly rank correlations with the next month's return were {n3(fp['mean'].momentum)} for momentum,
{n3(fp['mean'].low_volatility)} for low volatility and {n3(fp['mean'].reversal)} for reversal in development, and {n3(hp['mean'].momentum)},
{n3(hp['mean'].low_volatility)} and {n3(hp['mean'].reversal)} in the holdout. None is statistically significant.</li>
<li><b>What this does not show.</b> The sample is too short to rule out modest real effects. The result is a lack of evidence, not proof of absence.</li>
<li><b>Data mattered more than modelling.</b> Yahoo Finance lacked prices for about a fifth of the 2016 index, and the replacement source had wrong
adjusted returns around many spin-offs.</li></ul></div>

<h2>1. Question</h2>
<p>Momentum, low volatility and short-term reversal are among the most studied patterns in stock returns. Many backtests of them are flattered by three
habits: using today's index members, ignoring companies that disappeared, and reporting the best of many attempts. This study asks whether the signals
survive in large US stocks when those habits are removed.</p>
<p>Each signal has an economic rationale. <b>Momentum</b> may reflect slow reaction to news (Jegadeesh and Titman, 1993). <b>Low volatility</b> may
reflect investors who cannot borrow and so overpay for risky stocks (Frazzini and Pedersen, 2014). <b>Reversal</b> may be payment for providing
liquidity to forced sellers (Jegadeesh, 1990; Nagel, 2012).</p>

<h2>2. Data</h2>
<h3>Universe</h3>
<p>On each date the universe is the S&amp;P 500 as it was that day, from a public, sourced membership history. Its current list matches Wikipedia's exactly, and
about 93% of additions and removals since 2016 match to the day.</p>
<h3>Prices</h3>
<p>Yahoo Finance was rejected. It had the right company's price for 79.3% of member-days in 2016 and 61.5% in 2008. The gaps are not random: of 102
membership periods since 2016 that ended in an acquisition, Yahoo covered 2. It also returned another company's prices when a ticker had been reused:
<i>WM</i> in 2007 was Washington Mutual, not Waste Management.</p>
<p>Alpaca's consolidated US data covers at least 99.98% of member-days in every year from 2016 to 2026, including delisted companies. Silicon Valley Bank,
Signature Bank and First Republic are booked as total losses.</p>
<h3>Corporate events</h3>
<p>Alpaca's adjusted prices were wrong around many spin-offs. They showed TEGNA falling 78% on the day it spun off Cars.com. Returns on these days were
recomputed from raw prices as the value of everything a shareholder then held, divided by the previous close. In development, 35 of 61 logged events moved by
more than two percentage points.</p>

<h2>3. Method</h2>
<table class="words"><caption>Table 1. Signals, measured at each month-end. Higher always means a higher expected return.</caption>
<thead><tr><th>Signal</th><th>Definition</th></tr></thead><tbody>
<tr><td>Momentum</td><td>Total return from 12 months ago to 1 month ago</td></tr>
<tr><td>Low volatility</td><td>Minus the standard deviation of the last 252 daily returns</td></tr>
<tr><td>Reversal</td><td>Minus the past month's total return</td></tr>
<tr><td>Combination</td><td>Equal average of the three standardized ranks</td></tr></tbody></table>
<ul><li><b>Predictive power</b> is the information coefficient (IC): the rank correlation across stocks between a signal and the next month's return.
Its monthly average is tested with Newey-West errors.</li>
<li><b>Portfolios</b> hold the top tenth of stocks, or go long the top tenth and short the bottom tenth. They trade one day after the signal, pay 0.10% per
trade each way, and pay 0.50% a year to borrow shares.</li>
<li><b>Look-ahead</b> is tested directly: changing every return after a signal date must leave the signal unchanged.</li>
<li><b>Discipline.</b> Definitions, costs, tests and corrections were committed to the public repository before each stage was run. The period from 2024 was sealed before
any signal was computed, and opened once.</li></ul>
<p>As a check on the code, the momentum and reversal decile spreads were compared with Ken French's published factors. Their monthly correlations are 0.86
and 0.84. His factors also averaged close to zero over the same months.</p>

<h2>4. Do the signals predict returns?</h2>
<p><b>Not detectably.</b> Every 95% interval includes zero in both periods, and reversal, the best signal in development, was the worst in the holdout.</p>
{t_ic}
{fig("holdout", "Figure 1. Mean monthly IC with 95% intervals, development against holdout.", 88)}
<p><b>How strong would an effect have to be?</b> With this much month-to-month variation, development had an 80% chance of detecting an IC of about
{power['momentum']:.3f} for momentum, {power['low_volatility']:.3f} for low volatility and {power['reversal']:.3f} for reversal, before any
multiple-testing correction. Smaller effects would usually be missed.</p>
<h3>Decile returns, persistence and overlap</h3>
{fig("decile_returns", "Figure 2. Average monthly return by signal decile, before costs, 2017 to 2023.", 92)}
<ul><li><b>No steady pattern.</b> Average returns do not rise steadily from the weakest to the strongest decile for any signal.</li>
<li><b>Reversal fades at once.</b> Its IC falls from {n3(dec.loc['reversal', '1'])} in the first month to {n3(dec.loc['reversal', '2'])} in the second.</li>
<li><b>The signals barely overlap.</b> The largest average correlation is {cor.loc['momentum', 'low_volatility']:.2f}, between momentum and low volatility. Diversification was
available, but there was no return to diversify: the combination's IC was {n3(fs.loc['IC: combination', 'mean'])}.</li>
<li><b>Low volatility looks better once market risk is removed</b> (IC {n3(fs.loc['beta-adjusted IC: low_volatility', 'mean'])}, unadjusted p = {fs.loc['beta-adjusted IC: low_volatility', 'p']:.2f}).
That is the direction theory predicts, but it is not significant.</li></ul>

<h2>5. Do portfolios make money after costs?</h2>
<p><b>Not reliably.</b> In development every long-only portfolio trailed an equal-weighted holding of all members, and every long-short portfolio lost money. None of the gaps is
significant.</p>
{t_port}
<ul><li><b>Low volatility reduced risk, not much else.</b> Its Sharpe ratio was {perf.loc['low_volatility | long_only | equal', 'sharpe_net']:.2f} against {u.sharpe_net:.2f} for all members, with
about 30% less volatility.</li>
<li><b>Equal money long and short is not market neutral.</b> The low-volatility long-short portfolio had a beta of {n2(perf.loc['low_volatility | long_short | equal', 'beta'])} in a rising
market, which explains most of its loss.</li>
<li><b>Momentum's {pc(hf.loc['momentum | long_only', 'annual_net'])} a year in the holdout is not evidence of skill.</b> It took twice the volatility of the universe, and its gap has
t = {hs.t['momentum | long_only']:.1f}.</li>
<li><b>SPY did better than equal weighting</b> because the largest companies led the market. The equal-weighted universe is the fairer benchmark for equal-weighted portfolios.</li></ul>
<h3>Turnover and costs</h3>
<p>Reversal replaces {100 * chg.reversal:.0f}% of its top decile each month, against {100 * chg.momentum:.0f}% for momentum and {100 * chg.low_volatility:.0f}% for low volatility.
Before trading costs, only reversal beat the all-member benchmark or earned a positive long-short return, and the assumed cost was above its break-even point. Rebalancing weekly raises both the gross return and the cost.</p>
{t_cost}
<h3>Where returns came from</h3>
<p>Market, size, value, momentum and reversal factors explain 62% to 94% of the monthly variation in the eight equal-weighted portfolios. Loadings are as expected: {sig('momentum', 'long_short', 'Mom'):.2f} on
the momentum factor for momentum long-short, {sig('reversal', 'long_short', 'ST_Rev'):.2f} on the reversal factor for reversal long-short. None has a significant alpha. Two of the variants, inverse-volatility momentum and weekly reversal long-short, have alphas that are negative at the unadjusted 5% level.
Using today's sector labels, low volatility held {100 * sec.loc['Utilities', 'low_volatility']:.0f} points more in utilities and {100 * sec.loc['Consumer Staples', 'low_volatility']:.0f} more in consumer staples than the universe.</p>

<h2>6. Is the conclusion robust?</h2>
<p><b>Yes.</b> None of 31 further checks is significant after a Benjamini-Hochberg correction; the smallest adjusted p-value is {rt.p_bh.min():.2f}. Eight alternative lookbacks and 12 alternative
portfolio designs change nothing. A bootstrap reality check (White, 2000) asks whether the best of 12 signal variants beats the best of 12 useless ones. It does not (p = {float(rc.loc['p', 'value']):.2f}).</p>
<h3>Regimes</h3>
{fig("regimes", "Figure 3. Mean IC by market state, classified using past data only. Volatile means above-median 63-day volatility; rising means above the 200-day average.", 95)}
<p>Reversal predicted better in volatile or falling markets, and momentum in calm ones. This fits theory: when investors must sell, prices overshoot and rebound, which rewards those who provide
liquidity (Nagel, 2012) and hurts momentum (Daniel and Moskowitz, 2016). Three of the eight comparisons have unadjusted p-values below 0.05, but none survives correction, and only
{int(reg.months.iloc[0] - reg.loc['momentum: uptrend', 'months_true'])} months were in a falling market. It is a hypothesis for a longer sample, not a finding.</p>
<h3>Combining signals without overfitting</h3>
{fig("walk_forward", "Figure 4. Walk-forward IC when each month's choice uses only earlier months.", 74)}
<p>Every method that learned from past results did worse than fixed equal weights. Picking the past winner did worst, at {n3(wf['pick the winner'].mean())}. With signals this weak, past performance is mostly noise,
and fitting to it adds error.</p>

<h2>7. What did not work, and what was corrected</h2>
<ul><li><b>Failed hypotheses.</b> All three signals, their combination, volatility weighting, weekly reversal, beta scaling, turnover buffers and learned weights.</li>
<li><b>A data error found after the holdout was opened.</b> Honeywell showed a 45.5% gain on 29 June 2026 because the code missed a share combination on the day of its aerospace
spin-off. The correct return is {minus('-3.5%')}. The same test was rerun, the largest change in a primary IC was {honeywell:.4f}, and both runs are published. This report uses the corrected one.</li></ul>

<h2>8. Limits</h2>
<ul><li><b>Short history.</b> Free data with delisted stocks starts in 2016, so there is no 2008-style crisis. Ten years of data cannot settle whether these effects exist.</li>
<li><b>Large US companies only.</b> These effects are often reported to be stronger in smaller stocks, which are also costlier to trade.</li>
<li><b>Hand-entered events.</b> Older spin-off terms were checked for plausibility and against Yahoo where possible, not against filings. Departed companies mostly have no second price source.</li>
<li><b>Assumed costs.</b> They do not vary by stock or market stress, and shorts are assumed always available.</li>
<li><b>Prior knowledge.</b> The holdout was unseen by this project, but these signals are famous and their recent performance is public.</li></ul>

<h2>9. Conclusion</h2>
<p>In the S&amp;P 500 from 2017 to 2026, simple versions of momentum, low volatility and reversal gave no reliable edge after costs. The most useful next step is a longer sample:
the same code and tests could be run on CRSP data, which reaches back decades and records delisting returns. The regime pattern is the first
hypothesis to test there.</p>

<h2>References</h2><div class="refs">
<p>Benjamini, Y. and Hochberg, Y. (1995). Controlling the false discovery rate. <i>Journal of the Royal Statistical Society B</i>, 57(1).</p>
<p>Daniel, K. and Moskowitz, T. (2016). Momentum crashes. <i>Journal of Financial Economics</i>, 122(2).</p>
<p>Frazzini, A. and Pedersen, L. (2014). Betting against beta. <i>Journal of Financial Economics</i>, 111(1).</p>
<p>Holm, S. (1979). A simple sequentially rejective multiple test procedure. <i>Scandinavian Journal of Statistics</i>, 6(2).</p>
<p>Jegadeesh, N. (1990). Evidence of predictable behavior of security returns. <i>Journal of Finance</i>, 45(3).</p>
<p>Jegadeesh, N. and Titman, S. (1993). Returns to buying winners and selling losers. <i>Journal of Finance</i>, 48(1).</p>
<p>Nagel, S. (2012). Evaporating liquidity. <i>Review of Financial Studies</i>, 25(7).</p>
<p>Newey, W. and West, K. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. <i>Econometrica</i>, 55(3).</p>
<p>White, H. (2000). A reality check for data snooping. <i>Econometrica</i>, 68(5).</p></div>
<h3>Data sources</h3><div class="refs">
<p>Index membership: <a href="https://github.com/fja05680/sp500">github.com/fja05680/sp500</a> (MIT licence). Prices and corporate actions: Alpaca Market Data. Factor returns: Kenneth R. French Data Library. Price cross-check: Yahoo Finance.</p></div>
</body></html>"""

if __name__ == "__main__":
    out = ROOT / "report"
    out.mkdir(exist_ok=True)
    HTML(string=HTML_TEXT, base_url=str(ROOT)).write_pdf(out / "factor_research_report.pdf")
    print("written", out / "factor_research_report.pdf")
