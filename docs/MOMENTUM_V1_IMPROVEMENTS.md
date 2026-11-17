# five_minute_momentum_v1: why it fails and proposed improvements

Data: `data/raw/live_orders_all.csv` (Oct 25 – Nov 10, 2026), 882 settled momentum trades (early + standard), joined to `data/raw/KXBTC15M_all.csv` 15 s snapshots. Everything below is **descriptive and in-sample**: 53 losses are too few to confirm any cause. Treat the proposals as hypotheses for shadow testing, not proven fixes.

## 1. Why it fails

| # | Finding | Evidence |
|---|---|---|
| 1 | **No edge, asymmetric payoff.** Win rate ≈ average price paid, fees ≈ the whole net loss. One loss erases ~16 wins. | 53 losses / 882 (6.0%); avg win +$0.33, avg loss −$5.29; net −$17.6 on early+standard. |
| 2 | **Late entries lose more.** Entries with little time left are weaker setups; entries right at the start of the window (~300 s left, price already ≥ 0.95) rarely reverse. | Seconds left 27–197: ~9% loss. 266+: 2–3%. |
| 3 | **Low distance from strike (z).** Direction uses BRTI vs strike only, with no minimum distance. | z ≤ 1.5: 8–8.5% loss. z > 1.5: 4–5%. |
| 4 | **Early-momentum branch is the main loser.** | Early 8.7% loss (−$7.6) vs standard 3.5%. |
| 5 | **Cheap fills.** Price paid below the real win probability. | Fill ≤ 0.90: 18.5% loss. > 0.97: 0 losses. |
| 6 | **Size.** Budget-based sizing raised contracts from ~5 to ~8 while the edge stayed ~0. | 8 contracts: 9.7% loss, −$51. |
| 7 | **Vol spikes.** Largest reversals happened in 5-minute ranges > $300. | Oct 30 13:55 UTC, Nov 6 15:11–15:41 UTC. |
| 8 | **Odd fills.** Some losses filled at 0.13–0.78 although the rule needs ask ≥ 0.90. | Needs decision logs. |

## 2. Proposed improvements (shadow-test first)

1. **Seconds-left gate:** block or tighten entries late in the window, especially the early branch.
2. **z gate:** `z = |BRTI − strike| / (σ15 · √(sec_left / 15))`, require z ≥ 1.5 (also test 2.0). σ15 from the last ~20 BRTI changes (skip if < 8 points).
3. **Edge check:** require `Φ(z) − ask − fee ≥ margin` so the bot stops paying 0.95 for a 0.92 chance.
4. **Early branch off** or shadow-only.
5. **Spread as a soft signal** (see §3), not a hard rule yet.
6. **Submit-time guard:** re-read the book; abort if the best ask moved by more than ~0.03 or the BRTI side flipped.
7. **Risk:** fixed size (≤ 5 contracts), restore daily-loss/exposure limits, stop after 3 consecutive losses.
8. **Logging:** persist per-tick decisions (ask, bid, slopes, BRTI, quote age) so losses can be explained.

Success criteria before any live use: ≥ 300 shadow entries, ≥ 3 weeks, net P&L > 0 with slippage, max drawdown below v1.

## 3. Spread analysis: what if only spread ≤ 0.001 trades were allowed?

Spread = `ask − bid` of the chosen side, from the last 15 s snapshot before the order. Prices are in dollars, so 0.001 is 0.1¢ (the normal, tight market) and 0.01 is 1¢.

### 3.1 How many actual trades would be blocked

| | Trades | Losses | Loss rate | Net P&L |
|---|---|---|---|---|
| spread ≤ 0.001 (allowed) | 652 | 26 | 4.0% | +$16.9 |
| spread > 0.001 (blocked) | 230 (26%) | 27 | 11.7% | −$34.4 |

Almost all blocked trades have spread exactly 0.01 (194 of 230).

By entry mode:

| Mode | Allowed (n / loss / P&L) | Blocked (n / loss / P&L) |
|---|---|---|
| early | 240 / 5.4% / +$24.6 | 187 / 12.8% / −$32.2 |
| standard | 412 / 3.2% / −$7.8 | 43 / 7.0% / −$2.2 |

The filter mostly matters for the early branch. Standard entries are barely affected (9% blocked).

### 3.2 Would the filter make the bot unable to enter?

No, based on all snapshots in the last 300 s where the chosen-side ask ≥ 0.90:

* 1,651 of 1,691 markets (97.6%) have at least one snapshot with spread ≤ 0.001, so almost every market still has a tight moment to enter. For ask ≥ 0.95 it is 1,599 of 1,645 (97.2%).
* Only about 5% of qualifying snapshots have a wider spread (e.g. 0.01 appears 486 times vs 15,615 tight).
* The bot retries every tick, so blocked markets would mostly be **re-timed to a later tight tick**, not lost. The real cost is that a later entry can have a higher ask, or the opportunity can end.

### 3.3 The important caveat: spread is not predictive on its own

Across **all** snapshots (not only traded ones), win rates are about the same for tight and wide spreads:

| Ask band | Tight win rate | Wide win rate |
|---|---|---|
| 0.90–0.93 | 91.4% | 90.7% |
| 0.93–0.95 | 94.0% | 92.9% |
| 0.95–0.97 | 96.3% | 96.7% |
| 0.97–1.00 | 99.4% | 99.5% |

Yet 26% of actual trades had a wide spread, against ~5% of snapshots. That points to **selection by the order mechanics, not to spread itself**:

* An IOC limit at the ask fills when the quote is stale or thin and misses when price is rising (`quote_moved`). Wide-spread moments are more likely to be fills against a stale or moving book.
* Wide-spread trades also had worse price (median 0.913 vs 0.956), lower z (1.23 vs 1.74), and less time left (163 s vs 253 s), so the effect overlaps with findings 2–3.
* Within the same price bands the wide group still lost more (e.g. 0.93–0.95: 10.7% vs 4.2%), but the counts are small (28 trades).

### 3.4 Conclusion

* A hard spread ≤ 0.001 filter would block about one in four historical trades, mostly early-branch ones, and cost little in missed opportunities because tight ticks exist in ~97% of markets.
* It is likely a **proxy** for fills against a stale or moving book. A submit-time re-read of the book (improvement 6) plus the z and seconds-left gates probably capture the same effect more directly.
* Recommendation: log spread in shadow mode and compare outcomes with and without the filter. Do not rely on it alone.
