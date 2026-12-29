"""Performance measures from daily and monthly returns."""
import numpy as np
import pandas as pd
import statsmodels.api as sm


def monthly(r: pd.Series) -> pd.Series:
    return (1 + r).groupby(r.index.to_period("M")).prod() - 1


def max_drawdown(r: pd.Series) -> float:
    v = np.concatenate([[1.0], (1 + r).cumprod().to_numpy()])
    return float((v / np.maximum.accumulate(v) - 1).min())


def summary(daily: pd.DataFrame, rf: pd.Series | None) -> dict:
    """rf: monthly risk-free rate to subtract for the Sharpe ratio, or None for self-financing portfolios."""
    m = monthly(daily["net"])
    x = m - rf.reindex(m.index) if rf is not None else m
    years = len(daily) / 252
    return {"annual_net": (1 + daily["net"]).prod() ** (1 / years) - 1, "annual_vol": m.std() * 12 ** 0.5,
            "sharpe_net": x.mean() / x.std() * 12 ** 0.5, "max_drawdown": max_drawdown(daily["net"]),
            "annual_turnover": daily["traded"].sum() / 2 / years, "annual_cost": daily["cost"].sum() / years}


def attribution(monthly_return: pd.Series, factors: pd.DataFrame, lags: int = 3) -> pd.Series:
    """Regression on factor returns with Newey-West errors: monthly alpha, its t, loadings and R squared."""
    d = pd.concat([monthly_return.rename("y"), factors], axis=1).dropna()
    f = sm.OLS(d["y"], sm.add_constant(d.drop(columns="y"))).fit(cov_type="HAC", cov_kwds={"maxlags": lags, "use_correction": True}, use_t=True)
    return pd.concat([pd.Series({"alpha": f.params["const"], "alpha_t": f.tvalues["const"]}), f.params.drop("const"),
                      f.tvalues.drop("const").add_suffix("_t"), pd.Series({"r2": f.rsquared})])
