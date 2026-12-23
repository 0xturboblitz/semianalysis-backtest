"""Try to overturn the headline result: other benchmarks, entry times, weights, leave-one-out, missing names."""
import numpy as np, pandas as pd
import backtest as B

c = pd.read_csv("calls.csv", parse_dates=["date"])
P, bad = B.prices(set(c.ticker) | {"SOXX", "XSD", "QQQ"})
B.H["24m"] = 504
k = c[c.ticker.isin(P.columns)].reset_index(drop=True)
e = B.event_returns(k, P)
def show(name, x, col="SMH_6m"):
    s = B.summary(x, col)
    print(f"{name:42s} n={s['n']:3d} hit={s['hit']:.0%} mean={s['mean']:+.1%} median={s['median']:+.1%} CI[{s['lo']:+.1%},{s['hi']:+.1%}]")

print("== 24 months"); show("vs SMH", e, "SMH_24m"); show("vs SPY", e, "SPY_24m")
print("== other benchmarks")
for b in ("SOXX", "XSD", "QQQ"):
    Q = P.assign(SMH=P[b])
    x = B.event_returns(k, Q)
    show(f"{b} 6m", x); show(f"{b} 12m", x, "SMH_12m"); show(f"{b} 12m longs", x[x.dir == 1], "SMH_12m"); show(f"{b} 12m shorts", x[x.dir == -1], "SMH_12m")
print("== filters")
show("conf >= 2", e[e.conf >= 2]); show("conf >= 2, 12m", e[e.conf >= 2], "SMH_12m")
g = e.groupby("slug").agg(date=("date", "first"), SMH_6m=("SMH_6m", "mean"), SMH_12m=("SMH_12m", "mean")).reset_index(); g["ticker"] = g.slug
show("one vote per post", g); show("one vote per post, 12m", g, "SMH_12m")
t = e.groupby("ticker")[["SMH_6m", "SMH_12m"]].mean(); print(f"one vote per ticker: 6m {t.SMH_6m.mean():+.1%}, 12m {t.SMH_12m.mean():+.1%}")
print("== leave one ticker out (12m)")
for x in ("NVDA", "INTC", "AMD", "GOOGL", "005930.KS"):
    show(f"without {x}", e[e.ticker != x], "SMH_12m")
print("== direction by ticker (12m vs SMH)")
print(e.groupby(["ticker", "dir"]).SMH_12m.agg(["count", "mean", ("hit", lambda v: (v.dropna() > 0).mean())]).query("count >= 5").round(2).to_string())
A, I = P.to_numpy(), P.columns.get_indexer(k.ticker)
m, on = P.columns.get_loc("SMH"), P.index.searchsorted(k.date)  # first session on/after publication
for nm, a, b in (("day of publication", -1, 0), ("next day (before our entry)", 0, 1), ("day before", -2, -1)):
    ok = on + b < len(P); o = np.where(ok, on, 5)
    r = np.where(ok, k.dir * ((A[o + b, I] / A[o + a, I]) - (A[o + b, m] / A[o + a, m])), np.nan)
    print(nm, end=": "); show("", e.assign(z=r), "z")
miss = c[~c.ticker.isin(P.columns) | c.ticker.isin(["WOLF", "QRVO"]) & (c.date < "2025-09-29")]
n = e.SMH_6m.notna().sum()
print(f"== {len(miss)} calls without prices; if all lost 100%: {(e.SMH_6m.sum() - len(miss)) / (n + len(miss)):+.1%}, if all gained 100%: {(e.SMH_6m.sum() + len(miss)) / (n + len(miss)):+.1%}")
print("== placebo, random dates, same tickers and directions")
for nm, s, col in (("all vs SMH 12m", k, "SMH_12m"), ("longs vs SPY 12m", k[k.dir == 1], "SPY_12m"), ("shorts vs SPY 12m", k[k.dir == -1], "SPY_12m")):
    a, p = B.event_returns(s, P)[col].mean(), B.placebo(s, P, col, 300)
    print(f"{nm}: actual {a:+.1%}, random {p.mean():+.1%} [{np.percentile(p, 2.5):+.1%},{np.percentile(p, 97.5):+.1%}]")
L, S = e[e.dir == 1], e[e.dir == -1]
print(f"raw 12m move of names they liked {L.raw_12m.mean():+.1%} (median {L.raw_12m.median():+.1%}), disliked {-S.raw_12m.mean():+.1%} (median {-S.raw_12m.median():+.1%})")
cols = ["date", "ticker", "dir", "tier", "conf", "SMH_12m", "quote"]
print("== confidence 2-3 extremes, 12m"); x = e[e.conf >= 2].sort_values("SMH_12m")
print(x[cols].dropna().tail(12).to_string(max_colwidth=90)); print(x[cols].head(12).to_string(max_colwidth=90))
print("== is the 24-month result real?")
show("24m without NVDA", e[e.ticker != "NVDA"], "SMH_24m"); show("24m without NVDA, INTC", e[~e.ticker.isin(["NVDA", "INTC"])], "SMH_24m")
show("24m longs", e[e.dir == 1], "SMH_24m"); show("24m shorts", e[e.dir == -1], "SMH_24m"); show("24m tier A", e[e.tier == "A"], "SMH_24m"); show("24m conf >= 2", e[e.conf >= 2], "SMH_24m")
print(f"24m one vote per ticker {e.groupby('ticker').SMH_24m.mean().mean():+.1%}")
a, p = e.SMH_24m.mean(), B.placebo(k, P, "SMH_24m", 300); print(f"random dates {p.mean():+.1%} [{np.percentile(p, 2.5):+.1%},{np.percentile(p, 97.5):+.1%}] actual {a:+.1%}")
sh = []
for _ in range(300):  # same dates and directions, tickers shuffled among the calls: is it stock picking?
    sh.append(B.event_returns(k.assign(ticker=np.random.default_rng(_).permutation(k.ticker)), P)[["SMH_6m", "SMH_12m", "SMH_24m"]].mean())
sh = pd.DataFrame(sh)
for h in sh: print(f"shuffled tickers {h}: actual {e[h].mean():+.1%}, shuffled {sh[h].mean():+.1%} [{sh[h].quantile(.025):+.1%},{sh[h].quantile(.975):+.1%}] p={(sh[h] >= e[h].mean()).mean():.3f}")
print("== portfolio from newsletter launch, and sensitivity to start and end")
def line(name, s, side, start, end=None):
    r = B.portfolio(s[s.date >= start], P, side)
    r = r[r.index <= (end or P.index[-1])]
    x, m = B.stats(r, P), P.SMH.reindex(r.index).iloc[-1] / P.SMH.reindex(P.index)[P.index < r.index[0]].iloc[-1]
    spy = P.SPY.reindex(r.index).iloc[-1] / P.SPY[P.index < r.index[0]].iloc[-1]; y = 252 / len(r)
    print(f"{name:34s} from {r.index[0].date()} CAGR {x['CAGR']:+.1%} vs SMH {m**y-1:+.1%} SPY {spy**y-1:+.1%} | alpha {x['alpha_yr']:+.1%} t={x['alpha_t']:+.2f} beta {x['beta_SMH']:.2f}/{x['beta_SPY']:.2f} maxDD {x['maxDD']:.0%}")
for side in ("long", "short", "both"):
    line(f"all {side}", k, side, "2021-04-01"); line(f"tier A {side}", k[k.tier == "A"], side, "2021-04-01")
for s in ("2022-01-01", "2023-01-01", "2024-01-01", "2025-01-01"): line(f"long, calls since {s[:4]}", k, "long", s)
for z in ("2024-12-31", "2025-12-31", "2026-06-30"): line(f"long, until {z}", k, "long", "2021-04-01", z)
for x in ("NVDA", "AVGO", "CRDO", "000660.KS", "MU"): line(f"long without {x}", k[k.ticker != x], "long", "2021-04-01")
rnd = []
for i in range(200):  # random picks: same dates, tickers shuffled among the long calls' whole universe
    s = k[k.date >= "2021-04-01"]; s = s.assign(ticker=np.random.default_rng(i).permutation(s.ticker))
    r = B.portfolio(s, P, "long"); rnd.append(B.stats(r, P)["CAGR"])
print(f"shuffled-ticker long portfolios: median {np.median(rnd):+.1%} [{np.percentile(rnd,2.5):+.1%},{np.percentile(rnd,97.5):+.1%}]")
