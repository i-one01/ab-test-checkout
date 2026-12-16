"""Step 1: generate a synthetic e-commerce A/B test dataset and load it into SQLite.

Scenario: new one-page checkout (treatment) vs old multi-step checkout (control).
Known planted effects (so the analysis can be checked against ground truth):
  - +5% relative lift on desktop/tablet, +16% on mobile
  - +8% novelty boost in the first 3 days
  - a slight sample-ratio imbalance (50.3% treatment)
  - rare extreme order values (outliers)
"""
from pathlib import Path
import sqlite3
import numpy as np
import pandas as pd

SEED, N_USERS, DAYS = 42, 100_000, 14
START = pd.Timestamp("2026-11-23")
DATA = Path(__file__).resolve().parents[1] / "data"


def generate(rng: np.random.Generator):
    weights = np.array([1, 1, 1, 1, 1, .8, .75] * (DAYS // 7))
    day = rng.choice(DAYS, N_USERS, p=weights / weights.sum())
    device = rng.choice(["mobile", "desktop", "tablet"], N_USERS, p=[.58, .34, .08])
    channel = rng.choice(["organic", "paid", "email", "referral"], N_USERS, p=[.4, .3, .2, .1])
    country = rng.choice(["US", "UK", "DE", "FR", "CA", "BR"], N_USERS, p=[.4, .15, .12, .1, .13, .1])
    returning = rng.random(N_USERS) < 0.28
    date = (START + pd.to_timedelta(day, "D")).strftime("%Y-%m-%d")

    users = pd.DataFrame(dict(user_id=np.arange(1, N_USERS + 1), signup_date=date, country=country,
                              device=device, channel=channel, is_returning=returning.astype(int)))

    variant = np.where(rng.random(N_USERS) < 0.503, "treatment", "control")
    assignments = pd.DataFrame(dict(user_id=users.user_id, variant=variant, assigned_at=date))

    reach_p = 0.35 + 0.05 * (channel == "email") - 0.04 * (device == "mobile") + 0.04 * returning
    reached = rng.random(N_USERS) < reach_p
    base = 0.091 * np.where(device == "mobile", .85, np.where(device == "desktop", 1.2, 1.0)) \
                 * np.where(channel == "paid", .9, 1.0)
    lift = np.where(variant == "treatment", np.where(device == "mobile", 1.16, 1.05), 1.0)
    novelty = np.where((variant == "treatment") & (day < 3), 1.08, 1.0)
    converted = reached & (rng.random(N_USERS) < base * lift * novelty)

    value = np.exp(rng.normal(4.0, .55, N_USERS))
    value = np.where(rng.random(N_USERS) < .002, value * 12, value)  # outliers
    seconds = np.where(variant == "treatment", rng.normal(95, 25, N_USERS),
                       rng.normal(140, 35, N_USERS)).clip(20)

    orders = pd.DataFrame(dict(
        user_id=users.user_id, reached_checkout=reached.astype(int), converted=converted.astype(int),
        order_value=np.where(converted, value.round(2), np.nan),
        checkout_seconds=np.where(reached, seconds.round(0), np.nan), ordered_at=date))
    return users, assignments, orders


def main():
    DATA.mkdir(exist_ok=True)
    tables = dict(zip(["users", "assignments", "orders"], generate(np.random.default_rng(SEED))))
    with sqlite3.connect(DATA / "ab_test.db") as con:
        for name, df in tables.items():
            df.to_sql(name, con, index=False, if_exists="replace")
            df.to_csv(DATA / f"{name}.csv", index=False)
    print({k: len(v) for k, v in tables.items()}, "->", DATA)


if __name__ == "__main__":
    main()
