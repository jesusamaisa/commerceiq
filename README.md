# CommerceIQ

**End-to-end e-commerce analytics: from raw files to a PostgreSQL warehouse, 48 SQL analyses, a tested churn model and an API.**

![Python](https://img.shields.io/badge/python-3.12-blue) ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791) ![dbt](https://img.shields.io/badge/dbt-41%20data%20tests-FF694B) ![License](https://img.shields.io/badge/license-MIT-green)

An online shop wants to know who its valuable customers are, who is about to leave, what late
deliveries cost, and how many orders to expect next month. This project answers those questions
on two real datasets and states how sure each answer is.

**Contents:** [Results](#results) · [Architecture](#architecture) · [Quick start](#quick-start) ·
[Data problems](#data-problems-that-would-have-changed-the-results) · [SQL](#sql) · [Churn model](#churn-model) ·
[From score to decision](#from-score-to-decision) · [Other studies](#other-studies) · [API](#api) ·
[Project layout](#project-layout) · [Design decisions](#design-decisions) · [Tests](#tests) ·
[Limitations](#limitations) · [Data and licence](#data-and-licence)

## Results

| Question | Answer | How it was measured |
|---|---|---|
| What does a late delivery cost? | **1.96 stars** out of 5 (95% CI 1.92–2.00) | Regression on 95,830 orders, controlling for price, freight, state, category and month |
| Do customers come back after a late first delivery? | 2.5% vs 2.9%: **no proven difference** (p = 0.21) | 56,172 customers, equal 180-day window |
| Can we predict who stops buying? | **ROC-AUC 0.767**, against 0.656 for a recency rule | One untouched 90-day test period, 2,764 customers |
| Is a retention campaign worth it? | **Not under the default assumptions.** It pays when the offer saves 20% and costs a 5% discount | Realised outcomes on the test period, with a sensitivity table |
| How many orders in the next four weeks? | Daily error **17.5%** (WAPE), four-week total off by 12% on average | Eight rolling four-week backtests |
| Where does revenue come from? | The top 10% of customers bring **63%** | SQL on 5,839 customers |

![Retention by cohort](reports/figures/cohort_retention.png)

## Architecture

```mermaid
flowchart LR
    A[Olist CSV<br/>Online Retail II XLSX] -->|COPY| B[(PostgreSQL<br/>raw)]
    B --> C[dbt<br/>staging + 2 marts<br/>41 data tests]
    C --> D[48 SQL analyses]
    C --> E[Point-in-time<br/>features in SQL]
    E --> F[Churn model]
    E --> G[CLV · segments<br/>A/B study]
    C --> H[Forecast]
    F --> I[FastAPI]
    H --> I
    F -.-> J[MLflow]
    K[Airflow, monthly] -.-> A
```

**Why two datasets?** On Olist only 3.1% of customers ever order twice, so a churn model there would
score 97% accuracy by predicting that everyone leaves. Olist is used for logistics, reviews and
sales forecasting. Online Retail II, a wholesaler with frequent repeat orders, is used for
everything about customer behaviour.

## Quick start

You need [uv](https://docs.astral.sh/uv/) and Docker.

```bash
cp .env.example .env
docker compose up -d db
uv sync
```

**Try it with made-up data (no download):**

```bash
uv run commerceiq synthetic data/synthetic
uv run commerceiq run-all --raw-dir data/synthetic
```

**Use the real data:** download [Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
into `data/raw/olist` and [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii)
into `data/raw/online_retail_ii`, then run `uv run commerceiq run-all` (about 3 minutes).

`run-all` runs these steps, and each one is also a command of its own:

| Step | What it does |
|---|---|
| `ingest` | Loads the source files into the raw tables |
| `transform` | Builds staging and marts with dbt and runs the 41 data tests |
| `analyze` | Runs the 48 queries and saves their results |
| `train` | Selects, tests and saves the churn model, and logs the run to MLflow |
| `reports` | Campaign, segments, lifetime value, deliveries, forecast, experiments, and the figures |

**Serve the model:** `docker compose up -d api`, then open <http://127.0.0.1:8000/docs>.

**Schedule it:** `docker compose --profile airflow up -d airflow`, then open <http://127.0.0.1:8080>.

## Data problems that would have changed the results

- **Double-counted days.** The two sheets of the Online Retail II workbook both contain 1–9 December
  2010, so 1,088 invoices appear twice. Staging keeps one copy, and a dbt test guards it.
- **Orders that never happened.** The largest orders are typing errors cancelled minutes later.
  6,208 sale lines are matched to their cancellation and left out of revenue.
- **Leakage through cancellations.** Knowing on 1 September that an order will be cancelled in October
  is knowledge of the future. Features use the cancellation *time*, and a test rewrites the future to
  prove that they do not change.
- **Split carts.** A quarter of Olist's "second orders" are placed on the same day as the first.
  Counting days instead of orders lowers the return rate from 3.1% to 2.2%.
- **An export that fades out.** Olist's order counts drop to almost zero after 22 August 2018. The
  forecast stops on 19 August instead of learning a collapse that did not happen.

## SQL

The 48 queries in [`sql/analysis`](sql/analysis) each answer one business question, and
[their results](reports/sql/README.md) are generated from the warehouse. They cover joins, CTEs,
window functions, cohort and funnel analysis, gaps and islands, basket analysis, `ROLLUP`,
`LATERAL` and percentiles. [Three measured optimisations](docs/query-optimization.md) show how
query plans were read and fixed.

![Review score by delay](reports/figures/review_by_delay.png)

## Churn model

*Target:* an active customer (order in the last 180 days) places no order in the next 90 days.
80.6% of the gaps between orders are shorter than 90 days.

*Validation:* monthly snapshots with an expanding window. A model tested at date V only learns from
snapshots whose 90-day outcome was already known at V. The test period was used once.

| Model | Validation ROC-AUC | Test ROC-AUC | Test Brier | Test lift@10% |
|---|---:|---:|---:|---:|
| Recency rule | 0.670 | 0.656 | 0.239 | 1.61 |
| BG/NBD (order dates only) | 0.763 | 0.752 | 0.197 | 1.88 |
| Random forest | 0.769 | 0.763 | 0.203 | 1.86 |
| LightGBM (best of 6) | 0.776 | 0.773 | 0.200 | 1.84 |
| **Logistic regression (selected)** | **0.780** | 0.767 | 0.197 | 1.86 |
| **+ seasonal adjustment** | – | 0.767 | **0.191** | 1.86 |

- Logistic regression won on validation and was therefore selected. LightGBM came out 0.006 higher
  on the test period; switching after seeing that would turn the test set into a validation set.
- Churn is seasonal: 62% after December, 38% after September. Shifting the log-odds to last year's
  rate for the same month fixes most of the miscalibration.
- BG/NBD, which sees nothing but order dates, is only 0.015 behind (95% CI 0.005–0.026). Most of the
  signal is in when people buy, not in what they buy.

![Calibration](reports/figures/churn_calibration.png)

## From score to decision

Ranking customers by churn risk is not the best way to spend a budget: the riskiest customers are
often the ones who spend little. Ranking by expected profit does better, *if* the offer works.

| Offer saves | Discount | Customers contacted | Planned profit | Realised profit (95% interval) |
|---:|---:|---:|---:|---:|
| 5% | 5% | 0 | – | – |
| 5% | 10% | 0 | – | – |
| 10% | 5% | 19 | £12 | £56 (−£91 to £200) |
| 10% | 10% | 0 | – | – |
| 20% | 5% | 646 | £1,252 | £3,327 (£1,454 to £6,044) |
| 20% | 10% | 16 | £11 | £66 (−£30 to £167) |
| 30% | 5% | 1257 | £4,566 | £7,741 (£4,872 to £11,864) |
| 30% | 10% | 340 | £504 | £1,029 (£495 to £1,594) |

A customer is contacted when the expected profit is positive, a rule that needs no hindsight. In the
20% / 5% scenario one customer accounts for £988 of the £3,327. The save rate is an assumption. Measuring a 5-point improvement among the riskiest
customers would take 1,300 customers per group, and only 276 are in that group today.

## Other studies

- **Customer lifetime value.** BG/NBD and Gamma-Gamma are implemented from the papers and tested by
  recovering known parameters. Over a nine-month holdout they predicted 11,635 orders against 9,946
  actual (+17%); assuming an unchanged pace gives +104%. For picking the top 10% by future revenue
  the gain over simply ranking by past spend is small (62.3% vs 61.1% of revenue captured).
- **Segmentation.** K-Means explains 23% of the variance in future spending and is stable on resampled
  data (ARI 0.90). The hand-written RFM rule explains 19% and can be explained in one sentence.
  HDBSCAN leaves a third of the customers without a segment.
- **Forecasting.** Damped exponential smoothing beat seasonal ARIMA, LightGBM and two naive methods.
- **A/B testing.** On real spending with simulated assignment, CUPED raises the power to detect a 10%
  lift from 23% to 49%. Checking a running test ten times raises false alarms from 5% to 19%.

| | |
|---|---|
| ![Forecast](reports/figures/forecast_backtest.png) | ![Peeking](reports/figures/peeking.png) |

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Model and database status |
| GET | `/api/v1/model` | What is being served |
| POST | `/api/v1/churn/predict` | Risk, top three reasons, and a warning for unusual inputs |
| GET | `/api/v1/customers/{id}/churn` | The same for a customer in the warehouse |
| POST | `/api/v1/campaign/plan` | Whom to contact under your own cost assumptions |
| GET | `/api/v1/forecast` | Daily order forecast with an 80% interval |

## Project layout

```text
sql/ddl/                raw tables
dbt/                    staging, a marketplace mart and a retail mart, 41 data tests
sql/analysis/           48 business questions, one file each
sql/features/           churn features and purchase history as of a date
sql/optimization/       slow and fast versions of the measured queries
reports/                query results, metrics as JSON, figures
src/commerceiq/
  ingest.py db.py       loading with COPY
  analysis.py benchmark.py   run the queries, compare query plans
  churn.py explain.py   snapshots over time, model choice, SHAP reasons
  campaign.py           expected profit, whom to contact
  clv.py clv_report.py segmentation.py   lifetime value, customer groups
  forecast.py           rolling backtests
  delivery.py experiments.py experiment_report.py   late deliveries, A/B tests
  api.py cli.py         HTTP service, command line
  synthetic.py          made-up data with the quirks of the real files
dags/                   monthly Airflow run
tests/
```

## Design decisions

- **Features are computed in SQL, as of a date.** The same query builds the training data and the input of the
  service, so both see a customer in the same way.
- **Two yardsticks are always in the table**, a recency rule and a model that only knows order dates. A churn model that
  does not beat them is not worth running, and the training warns about it.
- **Money instead of accuracy.** The campaign study asks what a contact brings and costs, and says "do not run it" when that
  is the answer.
- **One source of numbers.** Every figure and table here comes from a JSON or CSV file that the pipeline writes.
- **Lifetime value models are written out.** BG/NBD and Gamma-Gamma are about 150 lines and are tested by recovering the
  parameters of simulated customers.

## Tests

```bash
uv run pytest -m "not db"   # 40 unit tests
uv run pytest -m db         # 22 tests that build a separate warehouse from synthetic data
```

## Limitations

- The nominal 80% forecast interval covered only 59% of the days. Orders fell by half within days in
  late May 2018, and no method saw it coming. Treat the interval as optimistic.
- The late-delivery effect is an association with controls, not an experiment.
- There is one test period of 90 days. The confidence intervals cover sampling noise, not the chance
  that next year behaves differently.
- SHAP values split credit between correlated features (visits in 90 days, in 180 days, active months),
  so single bars should not be over-read.
- Many Online Retail II customers are wholesalers. The numbers do not transfer to a consumer shop.
- Nothing monitors the served model after deployment, and there is no public demo yet.

## Data and licence

Code: [MIT](LICENSE). The data is not part of this repository.

- Olist and André Sionek, *Brazilian E-Commerce Public Dataset by Olist*, Kaggle, CC BY-NC-SA 4.0.
- Daqing Chen, *Online Retail II*, UCI Machine Learning Repository, 2019, CC BY 4.0.
  [doi:10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D)
- Fader, Hardie & Lee, *"Counting Your Customers" the Easy Way*, Marketing Science, 2005.
- Deng, Xu, Kohavi & Walker, *Improving the Sensitivity of Online Controlled Experiments by Utilizing
  Pre-Experiment Data*, WSDM, 2013.
