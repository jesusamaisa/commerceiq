# CommerceIQ

**End-to-end e-commerce analytics: from raw files to a PostgreSQL warehouse, 48 SQL analyses, a tested churn model and an API.**

![Python](https://img.shields.io/badge/python-3.12-blue) ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791) ![dbt](https://img.shields.io/badge/dbt-41%20data%20tests-FF694B) ![License](https://img.shields.io/badge/license-MIT-green)

An online shop wants to know who its valuable customers are, who is about to leave, what late
deliveries cost, and how many orders to expect next month. This project answers those questions
on two real datasets and states how sure each answer is.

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

## Data and licence

Code: [MIT](LICENSE). The data is not part of this repository.

- Olist and André Sionek, *Brazilian E-Commerce Public Dataset by Olist*, Kaggle, CC BY-NC-SA 4.0.
- Daqing Chen, *Online Retail II*, UCI Machine Learning Repository, 2019, CC BY 4.0.
  [doi:10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D)
- Fader, Hardie & Lee, *"Counting Your Customers" the Easy Way*, Marketing Science, 2005.
- Deng, Xu, Kohavi & Walker, *Improving the Sensitivity of Online Controlled Experiments by Utilizing
  Pre-Experiment Data*, WSDM, 2013.
