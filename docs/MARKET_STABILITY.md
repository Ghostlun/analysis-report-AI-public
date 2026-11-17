# Market stability monitor

`python run.py stability [hours]` (code in `src/stability.py`) measures whether KXBTC15M markets were stable and puts that next to live `five_minute_momentum_v1` results. Offline and read-only. It writes `outputs/actual/market_stability_daily.csv`.

## Why

In the Oct 21 – Nov 10 data, daily market stability explained live losses only weakly (17 live days, so treat everything as a hint, not a rule):

| Daily metric | Correlation with live loss rate |
|---|---|
| flip rate | 0.38 |
| strike-cross share | 0.19 |
| wide-spread share | 0.14 |
| 5 min BRTI range | 0.10 |
| BRTI volatility | 0.09 |

Nov 1 had one of the calmest ranges (about $28) and still lost 8.5% of trades. Nov 9 had a large range (about $87) and lost 1.6%. There is no reliable "this week will be bad" signal yet, so use this as monitoring, not prediction.

## Metrics (per market, entry window 20–300 s left)

| Metric | Meaning |
|---|---|
| `flip` | The side BRTI favoured at the first window snapshot lost at settlement. Closest to the strategy's own failure. Baseline is about 20%. |
| `vol` | Std of 15 s BRTI changes. |
| `rng` | BRTI max minus min in the window. |
| `cross` | BRTI crossed the strike inside the window. |
| `wide` | Chosen-side spread above 0.0015 at the first window snapshot. At that early snapshot prices are lower, so the share is high (about 60%). Do not compare it with the spread filter on trades at ask ≥ 0.90 (about 5% wide). |

## Outputs

* **Daily table:** the metrics above per UTC day, with live trades, loss rate and P&L.
* **Rolling window** (default 6 h, `python run.py stability 12` for 12 h): markets, flip rate, wide share, live losses, P&L, consecutive losses, and alerts.

## Alerts (defaults in `src/stability.py`)

* `ALERT_flip_rate`: flip rate above 30% with at least 20 markets in the window.
* `ALERT_consecutive_losses`: 3 or more losses in a row.

These thresholds are starting values, not tuned. Re-tune them only on new data, not the data used to pick them.

## How to use it

1. Refresh the CSVs first (`scripts\update_data.py` or `scripts\fetch_data.py`).
2. Run `python run.py stability` daily or every few hours.
3. Treat an alert as a reason to reduce size or pause and check the logs. It is not proof that the market is "unsafe".

## Limits

* Metrics come from 15 s collector snapshots, not the strategy's own tick data.
* Only about 3 weeks of data and 53 live losses, so correlations are noisy.
* The most direct guard is still a live kill-switch (consecutive losses, daily loss limit) inside the strategy itself. This report can only advise.
* Future work: log per-tick decisions (ask, bid, quote age) in the live runner so stability can be tied to individual losses.
