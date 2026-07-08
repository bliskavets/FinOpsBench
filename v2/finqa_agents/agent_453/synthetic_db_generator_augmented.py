import argparse
import os
import random
import sqlite3
from datetime import datetime

"""
Augmented synthetic database generator.

The goal is to make the underlying data model more realistic and
therefore harder to traverse than the very simple schema created for the
initial environment.  The key data points that must ultimately be
recoverable are the dividend cash receipts (in USD millions) for the
Chinese Acetate Ventures in 2010 and 2011 (71 M and 78 M).  All other
tables / rows are noise or require extra hops but do **not** alter the
truthful path to the answer.

Schema overview (all tables use INTEGER primary keys):

1) ventures
   id           INTEGER PK
   name         TEXT
   sector       TEXT
   country      TEXT

2) dividend_payments
   id           INTEGER PK
   venture_id   INTEGER  -- FK -> ventures.id
   fiscal_year  INTEGER
   amount_local REAL     -- amount in local currency (e.g. CNY)
   currency     TEXT      -- ISO currency code

3) fx_rates      (annual average rates vs USD)
   id           INTEGER PK
   fiscal_year  INTEGER
   currency     TEXT
   usd_rate     REAL     -- 1 unit of currency = ? USD

4) contributions   (irrelevant noise table)
   id           INTEGER PK
   venture_id   INTEGER
   fiscal_year  INTEGER
   amount_local REAL
   description  TEXT

5) expansions      (irrelevant noise table)
   id           INTEGER PK
   venture_id   INTEGER
   fiscal_year  INTEGER
   capacity_tons INTEGER

Design notes:
* Dividend amounts for the *Chinese Acetate Ventures* (venture #1) are
  stored *in local currency CNY* in dividend_payments.  To obtain the
  USD amount one needs to join to fx_rates and convert.  This introduces
  an extra hop compared with the minimal DB.
* Distractor ventures with their own dividends, currencies and random
  data are inserted to increase noise.
* Random data generation is reproducible via a fixed RNG seed.
"""

RNG = random.Random(42)


# ---------------------------------------------------------------------------
# Helper functions for reproducible noise data
# ---------------------------------------------------------------------------

COUNTRIES = [
    ("Germany", "EUR"),
    ("Japan", "JPY"),
    ("Brazil", "BRL"),
    ("United Kingdom", "GBP"),
    ("Canada", "CAD"),
]

SECTORS = [
    "Chemicals",
    "Energy",
    "Manufacturing",
    "Technology",
    "Transportation",
]


def random_venture_name():
    prefixes = ["Global", "Advanced", "Prime", "Dyno", "Apex", "Fusion"]
    suffixes = ["Holdings", "Industries", "Systems", "Logistics", "Plastics"]
    return f"{RNG.choice(prefixes)} {RNG.choice(suffixes)}"


def insert_noise_ventures(cur, n: int, starting_id: int) -> None:
    for i in range(n):
        name = random_venture_name()
        sector = RNG.choice(SECTORS)
        country, currency = RNG.choice(COUNTRIES)
        cur.execute(
            "INSERT INTO ventures (id, name, sector, country) VALUES (?, ?, ?, ?);",
            (starting_id + i, name, sector, country),
        )
        # generate 2009-2012 random dividend rows in local currency
        for year in range(2009, 2013):
            amount = round(RNG.uniform(10, 200), 2)
            cur.execute(
                "INSERT INTO dividend_payments (venture_id, fiscal_year, amount_local, currency) VALUES (?, ?, ?, ?);",
                (starting_id + i, year, amount, currency),
            )


# ---------------------------------------------------------------------------
# Core builder
# ---------------------------------------------------------------------------

def build_database(db_path: str):
    # ensure idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign keys (for future integrity, though not required here)
    cur.execute("PRAGMA foreign_keys = ON;")

    # Create tables ---------------------------------------------------------

    cur.execute(
        """
        CREATE TABLE ventures (
            id       INTEGER PRIMARY KEY,
            name     TEXT NOT NULL,
            sector   TEXT,
            country  TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE dividend_payments (
            id           INTEGER PRIMARY KEY,
            venture_id   INTEGER,
            fiscal_year  INTEGER,
            amount_local REAL,
            currency     TEXT,
            FOREIGN KEY (venture_id) REFERENCES ventures(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE fx_rates (
            id           INTEGER PRIMARY KEY,
            fiscal_year  INTEGER,
            currency     TEXT,
            usd_rate     REAL
        );
        """
    )

    # Irrelevant noise tables ------------------------------------------------
    cur.execute(
        """
        CREATE TABLE contributions (
            id            INTEGER PRIMARY KEY,
            venture_id    INTEGER,
            fiscal_year   INTEGER,
            amount_local  REAL,
            description   TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE expansions (
            id            INTEGER PRIMARY KEY,
            venture_id    INTEGER,
            fiscal_year   INTEGER,
            capacity_tons INTEGER
        );
        """
    )

    # ---------------------------------------------------------------------
    # Insert ground-truth venture: Chinese Acetate Ventures (id=1)
    # ---------------------------------------------------------------------

    venture_id = 1
    cur.execute(
        "INSERT INTO ventures (id, name, sector, country) VALUES (?, ?, ?, ?);",
        (venture_id, "Chinese Acetate Ventures", "Chemicals", "China"),
    )

    # Dividend amounts in *local currency* (CNY). We deliberately choose
    # round numbers that translate exactly to the known USD millions after
    # conversion via the fx_rate table.
    #
    # We want the USD equivalents to be: 56, 71, 78 (millions).
    # Pick fx rate 6.20 CNY per USD for all three years -> amounts_local:
    #   56 * 6.20 = 347.2  (2009)
    #   71 * 6.20 = 440.2  (2010)
    #   78 * 6.20 = 483.6  (2011)
    # These are stored as millions of CNY.
    dividends_cny = {
        2009: 347.2,
        2010: 440.2,
        2011: 483.6,
    }

    for year, amount_local in dividends_cny.items():
        cur.execute(
            "INSERT INTO dividend_payments (venture_id, fiscal_year, amount_local, currency) VALUES (?, ?, ?, ?);",
            (venture_id, year, amount_local, "CNY"),
        )

    # Insert FX rates for CNY (simplified constant rate)
    for year in (2009, 2010, 2011):
        cur.execute(
            "INSERT INTO fx_rates (fiscal_year, currency, usd_rate) VALUES (?, ?, ?);",
            (year, "CNY", 1.0 / 6.20),  # 1 CNY = 0.16129 USD approximately
        )

    # ---------------------------------------------------------------------
    # Insert noise ventures & data
    # ---------------------------------------------------------------------
    insert_noise_ventures(cur, n=8, starting_id=2)  # creates ventures with IDs 2-9

    # Random FX rates for noise currencies (2009-2012)
    other_currencies = {c for _, c in COUNTRIES}
    for year in range(2009, 2013):
        for currency in other_currencies:
            # Random realistic-ish fx rate: 1 unit of currency to USD
            rate = round(RNG.uniform(0.005, 1.5), 4)
            cur.execute(
                "INSERT INTO fx_rates (fiscal_year, currency, usd_rate) VALUES (?, ?, ?);",
                (year, currency, rate),
            )

    # Commit and close ------------------------------------------------------
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entrypoint
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be created",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
