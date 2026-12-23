# SemiAnalysis backtest

Does acting on SemiAnalysis' *public* posts make money? Rules fixed before any return was computed.

- **Corpus**: logged-out text of every newsletter post. Paywalled text, tweets and podcasts are excluded.
- **Call**: the author's own forward-looking view that a listed company will do better or worse than expected, backed by a verbatim quote. Facts, history, benchmarks and quoted third parties don't count.
- **Tier A**: talks about the stock, valuation, estimates or investors. **Tier B**: business winner/loser only.
- **Entry**: close of the first trading day strictly after publication. One call per ticker per post.
- **Primary test**: 6-month return minus SMH (short = sign flipped), all calls. Secondary: 1, 3, 12 months; vs SPY; tier A only; long and short separately.
- **Significance**: calls overlap, so bootstrap whole tickers and whole calendar quarters, never single calls.
- **Placebo**: same tickers and directions on random dates.
- **Portfolio**: equal weight, each call held 12 months, monthly alpha against SMH and SPY.

## Results (data to 2026-12-23)

366 public posts, 483 calls (269 long, 214 short), 101 priced tickers with 6-month results.

| Test | Hit rate | Mean | 95% CI |
|---|---|---|---|
| All calls vs SMH, 6 months (primary) | 50% | -0.4% | -3.7% to +3.2% |
| All calls vs SMH, 12 months | 48% | +4.0% | -2.7% to +9.9% |
| Explicit stock calls (tier A) vs SMH, 6 months | 45% | -0.3% | -5.7% to +5.7% |
| Longs vs SPY, 12 months | 53% | +25.3% | +6.6% to +48.5% |

- Same tickers on random dates score the same (6 months +1.3%, 12 months +3.5%).
- Long portfolio since launch: 27.5%/yr vs SMH 27.3% and SPY 12.0%; alpha -0.5%/yr (t = -0.1).
- Long + short: -1.0%/yr.
- 24 months looks better (+16.5%), but random dates give +16.8%. It was not a planned test.
- Industry predictions, random 69 of 328: 38 right, 9 partly, 15 wrong, 7 unclear. Excluding the already obvious: 21 right, 9 partly, 15 wrong.

## Limits

- Public text only. Paid notes, client data and tweets may be better or earlier.
- Changed after seeing results: the portfolio starts at the April 2021 launch. The original start, a single 2020 post, gave 25.8%/yr vs SMH 30.2%.
- Calls and verdicts were read by Claude. A blind second reader found 35 of 42 calls, all with the same direction.
- 7 calls have no price history (delisted). Total loss or doubling on all of them moves the 6-month mean only to -2.1% or +1.2%.

Run: `fetch_posts.py`, `shards.py`, readers follow `extraction_rules.md`, then `build_calls.py`, `backtest.py`, `robustness.py`.
