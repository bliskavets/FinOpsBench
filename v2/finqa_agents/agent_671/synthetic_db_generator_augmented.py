import argparse
import os
import sqlite3
import random

"""
Augmented Synthetic Database Generator
--------------------------------------
This script creates a richer SQLite database that models multiple stock-compensation
plans and their yearly activity.  Only one of the plans (the *2000 Incentive Stock
Plan*) contains the share-grant data that is relevant to the target question, while
other plans and tables add noise so the environment becomes more challenging.

Schema
======
1. stock_plans
   • plan_id      INTEGER  PRIMARY KEY
   • plan_name    TEXT     UNIQUE NOT NULL
   • start_year   INTEGER  NOT NULL
   • end_year     INTEGER  NOT NULL

2. annual_share_activity
   • plan_id            INTEGER  REFERENCES stock_plans(plan_id)
   • year               INTEGER
   • shares_granted     INTEGER  -- may be NULL if no grants that year
   • shares_sold        INTEGER  -- noisy / irrelevant for the main task
   • shares_repurchased INTEGER  -- noisy / irrelevant for the main task
   PRIMARY KEY(plan_id, year)

3. company_financials (pure distraction)
   • fiscal_year   INTEGER PRIMARY KEY
   • revenue       REAL
   • net_income    REAL

The correct answer (average shares granted 2002-2004) can still be obtained by
looking *only* at rows in `annual_share_activity` for the plan whose
`plan_name = '2000 Incentive Stock Plan'`.
"""

def seed_random_noise(years):
    """Return a dict {year: (granted, sold, repurchased)} with random values that
    are purposely *not* useful for the target answer.  Numbers are generated
    deterministically so the DB is reproducible.
    """
    rng = random.Random(42)
    data = {}
    for y in years:
        granted = rng.randint(0, 500_000)
        sold = rng.randint(0, 700_000)
        repurchased = rng.randint(0, 300_000)
        data[y] = (granted, sold, repurchased)
    return data

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten",
    )
    args = parser.parse_args()

    # Ensure idempotency
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    # 1. Create tables -------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE stock_plans (
            plan_id    INTEGER PRIMARY KEY,
            plan_name  TEXT    UNIQUE NOT NULL,
            start_year INTEGER NOT NULL,
            end_year   INTEGER NOT NULL
        );

        CREATE TABLE annual_share_activity (
            plan_id            INTEGER NOT NULL,
            year               INTEGER NOT NULL,
            shares_granted     INTEGER,
            shares_sold        INTEGER,
            shares_repurchased INTEGER,
            PRIMARY KEY (plan_id, year),
            FOREIGN KEY (plan_id) REFERENCES stock_plans(plan_id)
        );

        CREATE TABLE company_financials (
            fiscal_year INTEGER PRIMARY KEY,
            revenue     REAL,
            net_income  REAL
        );
        """
    )

    # 2. Populate stock_plans ----------------------------------------------
    plans = [
        (1, "2000 Incentive Stock Plan", 2000, 2009),  # relevant
        (2, "1995 Incentive Stock Plan", 1995, 2005),   # noise
        (3, "International ESPP",         1997, 2025),   # noise
        (4, "Legacy Phantom Plan",        1988, 1999),   # noise
    ]
    cur.executemany(
        "INSERT INTO stock_plans(plan_id, plan_name, start_year, end_year) VALUES (?,?,?,?);",
        plans,
    )

    # 3. Insert annual_share_activity data ----------------------------------
    # Ground-truth data for the main plan (plan_id = 1) — years 2002-2004
    truth_rows = [
        (1, 2002,  40_852,  None, None),
        (1, 2003, 333_712,  None, None),
        (1, 2004, 315_452,  None, None),
    ]

    # Add random—but reproducible—noise for the same years for other plans
    noise_years = [2002, 2003, 2004]
    noise_values = seed_random_noise(noise_years)

    noise_rows = []
    for plan_id in (2, 3, 4):
        for y in noise_years:
            g, s, r = noise_values[y]
            noise_rows.append((plan_id, y, g, s, r))

    # Insert everything
    cur.executemany(
        "INSERT INTO annual_share_activity(plan_id, year, shares_granted, shares_sold, shares_repurchased) "
        "VALUES (?,?,?,?,?);",
        truth_rows + noise_rows,
    )

    # 4. Populate company_financials with irrelevant but plausible data -----
    fin_rows = [
        (2002,  18.5e9, 1.3e9),
        (2003,  19.2e9, 1.4e9),
        (2004,  21.1e9, 1.6e9),
        (2005,  22.0e9, 1.8e9),
    ]
    cur.executemany(
        "INSERT INTO company_financials(fiscal_year, revenue, net_income) VALUES (?,?,?);",
        fin_rows,
    )

    conn.commit()
    conn.close()

if __name__ == "__main__":
    main()
