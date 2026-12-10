# Bitcoin Probability Lab — Live Testing on Kalshi

Recently, I started asking a simple question: **what is the best way to test an AI model that I built myself?**

I wanted something measurable. Bitcoin gave me continuous price data, and Kalshi gave me a legal event-contract
market with an API, clear settlement rules, and real execution. So I built models for Kalshi's 15-minute Bitcoin
markets, connected them to a private trading dashboard, and moved from backtesting into small-scale live testing.

This repository is the public record of that process: the models I tried, the mistakes I found, and the difference
between a high win rate and actually making money.

> This is a personal engineering and research project, not investment advice. The live system and credentials remain
> private, along with raw market data and account-level orders.

## The question I wanted to answer

Can my model find a probability advantage after the market price, Kalshi fees, slippage, execution delay, and sudden
Bitcoin reversals are included?

At first, a 94–95% win rate looked impressive. In live testing, I learned that accuracy alone is not enough: when a
contract costs around 94–96 cents, one full loss can erase many small wins.

## Latest available live week

I ran Momentum v2 in production during the latest seven-day window available in this dataset. The local order export
currently ends on November 22, 2026, so these figures do not describe performance after that date. The model behaved
reasonably on most days, but the week was not profitable.

| Live metric | Momentum v2 result |
|---|---:|
| Settled trades | 431 |
| Wins / losses | 406 / 25 |
| Win rate | 94.2% |
| Average fill price | $0.940 |
| Trading fees | $13.22 |
| Net P&L | **-$7.46** |
| ROI on fill cost | **-0.24%** |
| Rolling window | 2026-11-15 20:45 to 2026-11-22 20:45 UTC |

The weekly total hides the main issue. Momentum v2 made $17.20 on November 17, lost $30.27 on November 21, and
recovered $20.12 on November 22. The model was relatively stable until one difficult day erased several profitable
days. A 94.2% win rate was still slightly below what the average entry price and fees required.

### Where the losses came from

Momentum v2 has two entry modes. Their results were materially different during the same seven-day window.

| Entry mode | Settled trades | Win rate | Net P&L |
|---|---:|---:|---:|
| `momentum_early` | 201 | 90.55% | **-$20.65** |
| `momentum_standard` | 230 | 97.39% | **+$13.19** |

The deterioration was concentrated from November 19 through November 21. During those three days,
`momentum_early` recorded an 85.54% win rate and lost $43.15. `momentum_standard` recorded a 95.88% win rate and lost
$6.29. This does not prove that every early entry is bad, but it shows that early signals were much less resilient in
that market regime. My next change is to treat early entry as a separate risk decision rather than assuming it behaves
like the standard signal.

## Next study: equity-market connection

The unstable period happened while I was also watching a sharp selloff in the stock market. I have not established
that the two events were connected. My next study will compare Momentum v2 performance with S&P 500 and Nasdaq
returns, VIX changes, BTC realized volatility, and intraday drawdowns. I want to know whether a broader risk-off move
can provide an early warning to reduce position size or pause the model.

## Dataset snapshot

The current market-snapshot dataset ends on 2026-11-12 UTC. Live-order records continue through 2026-11-22 UTC.

| Item | Value |
|---|---:|
| Market snapshots | 132,436 |
| Distinct markets | 2,259 |
| Settled markets | 2,258 |
| Snapshot cadence | Approximately 15 seconds |
| BRTI reference coverage | 2026-10-21 to 2026-11-12 UTC |
| Live-order audit rows | 1,985, private and not approved for publication |

Raw data and account-level order records are not part of the intended public portfolio. See
[Data policy](data/README.md) and the [publication checklist](docs/PUBLICATION_CHECKLIST.md).

## What I tried

| Model or test | What happened | What I learned |
|---|---|---|
| Baseline replay | 94–95% win rates were often below fee-adjusted break-even | High accuracy can still lose money |
| Momentum v1 | Losses were asymmetric and concentrated in reversals | A few full-cost losses erased many small wins |
| Distance and volatility | Time-adjusted distance was more useful than raw BTC distance | Dollar distance must be interpreted by volatility and time |
| Pattern classifiers | Logit, gradient boosting, and kNN were close to market probabilities | No model established clear superiority |
| Execution sensitivity | Several apparent edges became negative with a 15-second delay | Fillability and adverse selection matter |
| Analog 4-minute model | Production-compatible artifact built from settled BRTI histories | Data pipeline validated; profitability not established |

## Models I have used

- Rule-based momentum and price-threshold strategies
- Logistic regression for calibrated outcome probabilities
- Gradient boosting for nonlinear price and timing patterns
- k-nearest-neighbour analog search for similar historical markets
- A four-minute model using strike distance, remaining time, volatility, and recent BTC movement
- Fee, slippage, delayed-fill, and break-even simulations

Read the concise [model comparison](reports/PORTFOLIO_SUMMARY.md) or the
[full strategy analysis](reports/KALSHI_STRATEGY_ANALYSIS.md).

## Research dashboards

The charts are generated from validated aggregate JSON, not directly from private order records.

### Market overview

![Market overview](assets/charts/market_overview.svg)

### Technical indicators

![Technical indicators](assets/charts/technical_indicators.svg)

### Prediction analysis

![Prediction analysis](assets/charts/prediction_analysis.svg)

### Strategy research

![Strategy research](assets/charts/strategy_research.svg)

Definitions and limitations are documented in [dashboard data mapping](docs/DASHBOARD_DATA_MAPPING.md) and
[validation findings](docs/VALIDATION_FINDINGS.md).

## Portfolio reports

1. [Model comparison summary](reports/PORTFOLIO_SUMMARY.md)
2. [Strategy comparison and model tests](reports/KALSHI_STRATEGY_ANALYSIS.md)
3. [Momentum v1 loss analysis](reports/MOMENTUM_V2_ANALYSIS.md)
4. [Pattern model and timing analysis](reports/PATTERN_MODEL_AND_TIMING_ANALYSIS.md)
5. [Analog four-minute entry study](reports/ANALOG_4MIN_ENTRY.md)
6. [Forward paper experiment plan](reports/KALSHI_EXPERIMENT_PLAN.md)
7. [Analog data validation](outputs/analog_4min_v1/DATA_VALIDATION.md)

Reports are frozen research snapshots. Their dates and assumptions are part of the result and should not be read as
current market performance.

## Methods demonstrated

- chronological development/test splits with markets kept intact;
- official settlement labels rather than outcomes inferred from the final snapshot;
- calibration, Brier score, and fee-adjusted break-even analysis;
- fee, slippage, delayed-fill, and limited-quantity scenarios;
- bootstrap uncertainty intervals, drawdown, and failure analysis;
- logistic regression, gradient boosting, kNN analogs, and rule-based baselines;
- reproducible aggregate dashboards and model artifacts;
- explicit documentation of negative, unstable, and inconclusive results.

## Repository structure

```text
assets/charts/       generated SVG portfolio charts
public/dashboards/   validated aggregate dashboard JSON
reports/             findings, limitations, and experiment design
docs/                data definitions, validation, and release guidance
shared/              public-safe dashboard loaders, metrics, and schemas
src/                 feature, replay, strategy, and model logic
experiments/         focused hypothesis checks
scripts/             dashboard builders and synthetic test-data generator
tests/               unit tests for the public-facing analytics layer
data/                local input boundary; raw files are private
outputs/             generated research artifacts
run.py               analysis command-line entry point
```

## Setup

Python 3.11+ is recommended.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Public-safe example data

Generate two deterministic synthetic markets without network access, credentials, Downloads access, or writes to
`data/raw/`:

```bash
python scripts/update_data.py
```

The generated records are labeled `synthetic_test_fixture` and are intended only for schema and pipeline tests.

## Reproduce the dashboard layer

With authorized local inputs available:

```bash
python -m unittest discover -s tests
python scripts/generate_dashboards.py
python scripts/generate_charts.py
```

The chart generator reads only `public/dashboards/*.json`.

## Research CLI

| Command | Purpose |
|---|---|
| `python run.py actual` | Audit actual fills and reconstruct entry-time features |
| `python run.py simulated` | Compare momentum v1 and the selected v2 hypothesis |
| `python run.py filters` | Measure individual v2 filter impact |
| `python run.py model` | Evaluate pattern logit, gradient boosting, and kNN models |
| `python run.py gap` | Fit and replay time-specific distance thresholds |
| `python run.py legacy <name>` | Run a focused historical experiment |

`python run.py check` validates headline values from an older frozen report and currently fails on the enlarged dataset.
The reason is documented in [validation findings](docs/VALIDATION_FINDINGS.md); expectations should not be silently
changed merely to make the check pass.

## Public data note

This repository contains code, aggregate results, and synthetic examples. Raw snapshots, live orders, credentials,
and account-level records stay in the private production repository.

## What I am working on now

- Measuring live performance over a longer period and more Bitcoin market regimes
- Comparing predicted probability with actual settlement and fill price
- Detecting dangerous late reversals before entering a trade
- Testing whether the four-minute analog model adds value after fees and latency
- Keeping the model in shadow or small-size testing until live evidence is strong enough
