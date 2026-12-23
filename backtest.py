"""Backtest dated calls (calls.csv: slug,date,ticker,dir,tier,conf) under the rules in README.md."""
import json, pathlib, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, statsmodels.api as sm

HERE = pathlib.Path(__file__).parent
CACHE = HERE / "data/raw/prices"
H = {"1m": 21, "3m": 63, "6m": 126, "12m": 252}
FX = {".KS": "KRW=X", ".KQ": "KRW=X", ".TW": "TWD=X", ".TWO": "TWD=X", ".T": "JPY=X", ".HK": "HKD=X", ".AS": "EUR=X", ".DE": "EUR=X", ".PA": "EUR=X", ".SS": "CNY=X", ".SZ": "CNY=X"}
rng = np.random.default_rng(0)

def fetch(t):
    f = CACHE / f"{t}.csv"
    if not f.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(t)}?period1=1577836800&period2={int(time.time())}&interval=1d&events=div%2Csplit"
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30))["chart"]["result"][0]
            s = pd.Series(d["indicators"]["adjclose"][0]["adjclose"], pd.to_datetime(np.array(d["timestamp"]) + d["meta"]["gmtoffset"], unit="s").normalize())
        except Exception as e:
            return t, repr(e)
        s[~s.index.duplicated(keep="last")].dropna().to_csv(f)
    return t, pd.read_csv(f, index_col=0, parse_dates=True).iloc[:, 0]

def prices(tickers):
    fx = lambda t: next((v for k, v in FX.items() if t.endswith(k)), None)
    need = sorted({*tickers, "SMH", "SPY", *filter(None, map(fx, tickers))})
    with ThreadPoolExecutor(6) as ex:
        got = dict(ex.map(fetch, need))
    bad = {t: v for t, v in got.items() if isinstance(v, str)}
    days, P = got["SMH"].index, {}
    for t in {*tickers, "SMH", "SPY"} - bad.keys():
        s = got[t].reindex(days.union(got[t].index)).ffill(limit=7)
        if fx(t):
            s = s / got[fx(t)].reindex(s.index, method="ffill")
        P[t] = s.reindex(days)
    return pd.DataFrame(P), bad

def event_returns(c, P):
    i = P.index.searchsorted(pd.to_datetime(c.date), side="right")  # strictly after publication day
    c, col, A = c.copy(), P.columns.get_indexer(c.ticker), P.to_numpy()
    for h, n in H.items():
        ok = i + n < len(P)
        j = np.where(ok, i, 0)
        r = lambda k: np.where(ok, A[j + n * ok, k] / A[j, k] - 1, np.nan)
        x = r(col)
        c[f"raw_{h}"] = c.dir * x
        for b in ("SMH", "SPY"):
            c[f"{b}_{h}"] = c.dir * (x - r(P.columns.get_loc(b)))
    return c

def cluster_ci(x, g, n=4000):
    d = pd.DataFrame({"x": x, "g": g}).dropna().groupby("g").x.agg(["sum", "count"]).to_numpy()
    k = rng.integers(0, len(d), (n, len(d)))
    return np.percentile(d[k, 0].sum(1) / d[k, 1].sum(1), [2.5, 97.5])

def summary(e, col):
    x = e[col].dropna()
    if len(x) < 5:
        return {"n": len(x)}
    q = pd.to_datetime(e.date).dt.tz_localize(None).dt.to_period("Q").astype(str)
    cis = [cluster_ci(e[col], e.ticker), cluster_ci(e[col], q)]
    lo, hi = max(cis, key=lambda v: v[1] - v[0])
    return {"n": len(x), "tickers": e.ticker[x.index].nunique(), "hit": (x > 0).mean(), "mean": x.mean(), "median": x.median(), "lo": lo, "hi": hi}

def placebo(c, P, col="SMH_6m", n=400):
    """Same tickers and directions, random publication dates over the same span."""
    span, out = P.index[(P.index >= c.date.min()) & (P.index <= c.date.max())], []
    for _ in range(n):
        out.append(event_returns(c.assign(date=rng.choice(span, len(c))), P)[col].mean())
    return np.array(out)

def portfolio(c, P, side, hold=252, cost=0.001, borrow=0.02):
    """Latest view per ticker, held 12 months, equal weight, rebalanced monthly."""
    W = pd.DataFrame(np.nan, P.index, sorted(c.ticker.unique()))
    for r in c.sort_values("date").itertuples():
        i = P.index.searchsorted(pd.Timestamp(r.date), side="right")
        W.iloc[i:i + hold, W.columns.get_loc(r.ticker)] = r.dir
        W.iloc[i + hold:, W.columns.get_loc(r.ticker)] = np.nan
    S = W.where(P[W.columns].notna()).fillna(0)
    S = S.clip(lower=0) if side == "long" else S.clip(upper=0) if side == "short" else S
    R, out, prev = P[W.columns].pct_change(fill_method=None).fillna(0), [], pd.Series(0.0, W.columns)
    for _, idx in P.index.to_series().groupby(P.index.to_period("M")):
        s = S.loc[idx.iloc[0]]                                     # known at first close of the month
        w = s / max(s.abs().sum(), 1)
        later = P.index[(P.index > idx.iloc[0]) & (P.index <= P.index[min(P.index.get_loc(idx.iloc[-1]) + 1, len(P) - 1)])]
        g = (1 + R.loc[later]).cumprod()
        v = 1 + ((g - 1) * w).sum(axis=1)
        r = v / v.shift(fill_value=1) - 1
        if len(r) and (out or w.any()):                            # start at the first position
            r.iloc[0] -= cost * (w - prev).abs().sum() + borrow / 12 * w.clip(upper=0).abs().sum()
            prev, _ = w, out.append(r)
    return pd.concat(out)

def stats(r, P):
    m = (1 + r).resample("ME").prod() - 1
    b = (P[["SMH", "SPY"]].pct_change().reindex(r.index) + 1).resample("ME").prod() - 1
    fit = sm.OLS(m, sm.add_constant(b)).fit(cov_type="HAC", cov_kwds={"maxlags": 3})
    v = (1 + r).cumprod()
    return {"CAGR": v.iloc[-1] ** (252 / len(r)) - 1, "vol": r.std() * 252 ** .5, "maxDD": (v / v.cummax() - 1).min(), "alpha_yr": fit.params["const"] * 12, "alpha_t": fit.tvalues["const"], "beta_SMH": fit.params["SMH"], "beta_SPY": fit.params["SPY"]}

if __name__ == "__main__":
    c = pd.read_csv(HERE / "calls.csv", parse_dates=["date"])
    P, bad = prices(set(c.ticker))
    print("no price data:", bad)
    e = event_returns(c[c.ticker.isin(P.columns)], P)
    e.to_csv(HERE / "data/event_returns.csv", index=False, float_format="%.4f")
    cuts = {"all": e.index == e.index, "tier A": e.tier == "A", "tier B": e.tier == "B", "long": e.dir == 1, "short": e.dir == -1, "A long": (e.tier == "A") & (e.dir == 1), "A short": (e.tier == "A") & (e.dir == -1), "conf 3": e.conf == 3}
    cuts |= {str(y): e.date.dt.year == y for y in sorted(e.date.dt.year.unique())}
    T = pd.DataFrame([{"cut": k, "col": f"{b}_{h}"} | summary(e[m], f"{b}_{h}") for k, m in cuts.items() for b in ("SMH", "SPY", "raw") for h in H])
    T.to_csv(HERE / "data/summary.csv", index=False, float_format="%.4f")
    print(T[T.col.isin(["SMH_6m", "SMH_12m", "SPY_12m"])].round(3).to_string())
    ec = e[["date", "ticker", "dir", "tier", "conf"]]
    for name, sub in {"all": ec, "tier A": ec[ec.tier == "A"]}.items():
        a, p = event_returns(sub, P)["SMH_6m"].mean(), placebo(sub, P)
        print(f"placebo {name}: actual {a:.3f}, random dates {p.mean():.3f} (95% {np.percentile(p, 2.5):.3f} to {np.percentile(p, 97.5):.3f}), p={(p >= a).mean():.3f}")
    live = ec[ec.date >= "2021-04-01"]  # newsletter launch; the lone 2020 post was not investable
    curves = {f"{n} {s}": portfolio(sub, P, s) for n, sub in {"all": live, "tier A": live[live.tier == "A"]}.items() for s in ("long", "short", "both")}
    first = min(r.index[0] for r in curves.values())
    curves |= {b: P[b].pct_change()[P.index >= first] for b in ("SMH", "SPY")}
    print(pd.DataFrame({k: stats(r, P) for k, r in curves.items()}).T.round(3).to_string())
    pd.DataFrame(curves).to_csv(HERE / "data/portfolio_daily.csv", float_format="%.6f")
