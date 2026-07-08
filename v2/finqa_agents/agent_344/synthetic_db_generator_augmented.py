import argparse
import sqlite3
import random

"""
Augmented Synthetic Finance DB Generator
---------------------------------------
This generator creates a richer schema than the original version in order to
increase the reasoning hops that an autonomous agent must perform.

Schema overview (only the relevant part is documented):

1. vesting_bucket
   bucket_name TEXT PRIMARY KEY
   description TEXT

   Examples of bucket_name: "2017", "2018", …, "2021", "thereafter", "2022", "2023" …

2. restricted_stock_vestings
   plan        TEXT   -- e.g. "PlanA", "PlanB" (only PlanA is relevant)
   bucket_name TEXT   -- FK to vesting_bucket
   shares      INTEGER NOT NULL  -- number of shares scheduled to vest in the bucket
   PRIMARY KEY (plan, bucket_name)

Extra decoy data (not useful for the question):
----------------------------------------------
- We create a *second* plan ("PlanB") with randomly generated numbers so that the
  database contains tempting but irrelevant information.
- We also create a mocked-up table called `daily_stock_price` containing daily
  close prices for a fictitious share symbol.  No tools will expose that, but
  it makes the database noisier.

Correct numbers for PlanA (taken from the disclosure):
-----------------------------------------------------
 bucket_name   shares (PlanA)
 2017          1,476,832
 2018          2,352,443
 2019          4,358,728
 2020            539,790
 2021            199,850
 thereafter      110,494   <-- the only bucket after 2021
 (additional buckets 2022-2024 are inserted with 0 shares for PlanA)

Total outstanding (PlanA) is therefore 9,038,137 which keeps the correct ratio
110,494 / 9,038,137 ≈ 1.22 %  ⇒ rounds to 1 %.
"""

PLAN_A_SHARES = {
    "2017": 1_476_832,
    "2018": 2_352_443,
    "2019": 4_358_728,
    "2020":   539_790,
    "2021":   199_850,
    "thereafter": 110_494,
    # future buckets carry **zero** so that they should not influence the answer
    "2022": 0,
    "2023": 0,
    "2024": 0,
}

# For PlanB we fill each real bucket with a random number to increase noise.
random.seed(42)
PLAN_B_SHARES = {bucket: random.randint(100_000, 5_000_000) for bucket in PLAN_A_SHARES}


def create_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # -- Drop old objects so that the script is idempotent ------------
    cur.executescript(
        """
        PRAGMA foreign_keys = OFF;
        DROP TABLE IF EXISTS daily_stock_price;
        DROP TABLE IF EXISTS restricted_stock_vestings;
        DROP TABLE IF EXISTS vesting_bucket;
        """
    )

    # -- Core schema ---------------------------------------------------
    cur.execute(
        """
        CREATE TABLE vesting_bucket (
            bucket_name TEXT PRIMARY KEY,
            description TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE restricted_stock_vestings (
            plan        TEXT,
            bucket_name TEXT,
            shares      INTEGER NOT NULL,
            PRIMARY KEY (plan, bucket_name),
            FOREIGN KEY (bucket_name) REFERENCES vesting_bucket(bucket_name)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE daily_stock_price (
            trade_date TEXT,
            symbol     TEXT,
            close      REAL,
            PRIMARY KEY (trade_date, symbol)
        )
        """
    )

    # -----------------------------------------------------------------
    # Populate tables
    # -----------------------------------------------------------------
    bucket_rows = [(b, f"Restricted shares scheduled to vest during {b} " if b.isdigit() else "Shares vesting beyond the disclosed horizon") for b in PLAN_A_SHARES]
    cur.executemany("INSERT INTO vesting_bucket VALUES (?, ?)", bucket_rows)

    # Insert PlanA (relevant) and PlanB (decoy) rows
    rows = []
    for bucket, shares in PLAN_A_SHARES.items():
        rows.append(("PlanA", bucket, shares))
    for bucket, shares in PLAN_B_SHARES.items():
        rows.append(("PlanB", bucket, shares))
    cur.executemany("INSERT INTO restricted_stock_vestings VALUES (?, ?, ?)", rows)

    # A tiny bit of completely irrelevant noise (daily prices)
    for d in range(1, 6):  # 5 fake trading days
        cur.execute(
            "INSERT INTO daily_stock_price VALUES (?, ?, ?)",
            (f"2025-01-0{d}", "KMI", random.uniform(15, 20)),
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Output SQLite database file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
