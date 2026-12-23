"""Merge reader output into calls.csv and predictions.csv, checking every quote against its source post."""
import glob, json, re
import pandas as pd

norm = lambda s: re.sub(r"\s+", " ", s)
post = {}
for f in glob.glob("data/raw/*.json"):
    p = json.load(open(f))
    post[p["slug"]] = p | {"text": norm(p["title"] + " " + p["text"])}
rows = [json.loads(l) for f in sorted(glob.glob("data/raw/[oln]*.jsonl")) for l in open(f) if l.strip()]
d = pd.DataFrame(rows)
ok = [r.slug in post and norm(r.quote) in post[r.slug]["text"] for r in d.itertuples()]
print("rejected quotes:", d[~pd.Series(ok)][["slug", "quote"]].to_dict("records"))
d = d[ok].copy()
d["date"] = [pd.Timestamp(post[s]["date"]).strftime("%Y-%m-%d") for s in d.slug]
c = d[d.kind == "call"].copy()
c["dir"], c["conf"] = c.dir.astype(int), c.conf.astype(int)
n = len(c)
c = c.sort_values("conf", ascending=False).drop_duplicates(["slug", "ticker"]).sort_values(["date", "slug", "ticker"])
print("calls", len(c), "dropped duplicates", n - len(c))
c[["date", "slug", "ticker", "dir", "tier", "conf", "quote", "why"]].to_csv("calls.csv", index=False)
q = d[d.kind == "pred"].sort_values(["date", "slug"])
q[["date", "slug", "claim", "due", "topic", "quote"]].to_csv("predictions.csv", index=False)
print("predictions", len(q))
