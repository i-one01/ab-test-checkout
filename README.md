# A/B Test: One-Page Checkout vs Multi-Step Checkout

End-to-end experiment analysis on a synthetic e-commerce dataset: data generation, SQL exploration,
hypothesis testing, and a dashboard.

## Question
Does a new one-page checkout increase conversion compared with the old multi-step checkout?

- **H0:** conversion rate is the same in both variants
- **H1:** the new checkout has a higher conversion rate
- **Primary metric:** orders / users who reached checkout. **Guardrails:** order value, checkout time
- **Test:** two-proportion z-test, alpha = 0.05

## Data (synthetic, SQLite)
| Table | Grain | Key columns |
|---|---|---|
| `users` | visitor | device, channel, country, is_returning, signup_date |
| `assignments` | user in test | variant (control / treatment) |
| `orders` | user outcome | reached_checkout, converted, order_value, checkout_seconds |

Planted traps to find during exploration: slight sample-ratio imbalance, order-value outliers, novelty effect, a bigger lift on mobile.

## Run it
```bash
pip install -r requirements.txt
python src/generate_dataset.py   # creates data/*.csv and data/ab_test.db
python src/analyze.py            # runs SQL + stats, builds dashboard/index.html
```
Open `dashboard/index.html` in a browser. Queries are listed in `sql/analysis.sql`.

## Results
Conversion 8.88% -> 9.91% (+11.5% relative), z = 3.26, p = 0.0011, 95% CI for the difference +0.41 to +1.64 pp.
Order value held and checkout time fell about 32%. Recommendation: ship the new checkout.

## Project structure
```
src/generate_dataset.py   data simulation
src/analyze.py            SQL + statistics + dashboard build
sql/analysis.sql          exploration and analysis queries
dashboard/                HTML template and generated dashboard
data/                     generated CSV files and SQLite database
```

## Ideas to extend
Power and sample-size calculator, segment analysis by channel, CUPED variance reduction, Bayesian version.
# ab-test-checkout
