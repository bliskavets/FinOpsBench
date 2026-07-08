import argparse
import os
import sqlite3

"""
Synthetic Database Generator (Augmented Version)
------------------------------------------------
This script creates a *richer* SQLite database than the minimal version used in
step-2.  The goal is to make the retrieval path longer and introduce potential
"traps" for an agentic solver while ensuring that the true answer is still
reachable.

Schema (star-schema-like):

1. segments
   segment_id  INTEGER PRIMARY KEY
   name        TEXT UNIQUE            -- e.g. "Consumer Packaging"

2. regions
   region_id   INTEGER PRIMARY KEY
   name        TEXT UNIQUE            -- e.g. "North America"

3. currency_rates
   currency    TEXT                  -- ISO currency code
   year        INTEGER
   to_usd      REAL                  -- multiplier to convert *from* currency *to* USD
   PRIMARY KEY (currency, year)

4. sales
   segment_id      INTEGER           -- FK → segments.segment_id
   region_id       INTEGER           -- FK → regions.region_id (can also be a meta-region "All")
   year            INTEGER
   amount_million  REAL              -- amount expressed in the *original* currency
   currency        TEXT              -- currency of amount_million
   PRIMARY KEY (segment_id, region_id, year)

Important design choices for added complexity:
• Total Consumer Packaging sales are NOT stored directly.  They must be
  recomputed by aggregating the regional rows of segment "Consumer Packaging".
• Some regional rows are denominated in non-USD currencies (EUR) which requires
  a currency conversion hop (using the currency_rates table) before the
  aggregation.
• Extra segments ("Industrial Packaging", "Pulp") and extra regions are
  inserted so that naïve agents can be distracted.
• Additional years are populated to increase table size.

The final answer still derives from:
  – North-American Consumer Packaging 2014 sales: 2.0 billion → 2 000 million USD
  – Total Consumer Packaging 2014 sales after currency conversion:
        2 000  (NA, USD)
      +   640×1.25=800  (Europe, EUR)
      +   400  (Asia, USD)
      +   203  (Latin America, USD)
      = 3 403 million USD
  – Percentage = round(2 000 / 3 403 · 100) = 59 % (matches ground truth)
"""


###############################################################################
# Data to seed the database
###############################################################################

SEGMENTS = [
    (1, "Consumer Packaging"),
    (2, "Industrial Packaging"),
    (3, "Pulp"),
]

REGIONS = [
    (1, "North America"),
    (2, "Europe"),
    (3, "Asia"),
    (4, "Latin America"),
    (5, "Middle East"),  # noise
]

# Currency conversion rates (to USD).  Only a subset is needed for 2014, but we
# add extra years & currencies for realism.
CURRENCY_RATES = [
    ("USD", 2012, 1.0),
    ("USD", 2013, 1.0),
    ("USD", 2014, 1.0),
    ("EUR", 2012, 1.29),
    ("EUR", 2013, 1.31),
    ("EUR", 2014, 1.25),
    ("JPY", 2014, 0.0094),   # distraction
]

# Sales fact rows: (segment_id, region_id, year, amount_million, currency)
SALES_ROWS = [
    # ──────────────────────────────────────────────────────────
    # Consumer Packaging (segment_id = 1)
    # 2014 by region – these four rows add up (after FX) to 3 403
    (1, 1, 2014, 2000.0, "USD"),  # North America
    (1, 2, 2014, 640.0,  "EUR"),  # Europe (→ 800 USD)
    (1, 3, 2014, 400.0,  "USD"),  # Asia
    (1, 4, 2014, 203.0,  "USD"),  # LatAm

    # 2013 (noise but internally consistent)
    (1, 1, 2013, 2000.0, "USD"),
    (1, 2, 2013, 650.0,  "EUR"),
    (1, 3, 2013, 450.0,  "USD"),
    (1, 4, 2013, 335.0,  "USD"),

    # 2012 (noise)
    (1, 1, 2012, 1800.0, "USD"),
    (1, 2, 2012, 640.0,  "EUR"),
    (1, 3, 2012, 370.0,  "USD"),
    (1, 4, 2012, 360.0,  "USD"),

    # ──────────────────────────────────────────────────────────
    # Industrial Packaging (segment_id = 2) – distraction rows
    (2, 1, 2014, 3100.0, "USD"),
    (2, 2, 2014, 900.0,  "USD"),

    # Pulp (segment_id = 3) – distraction
    (3, 1, 2014, 895.0,  "USD"),
]

###############################################################################
# Helper : build database
###############################################################################

def build_db(db_path: str):
    # Delete existing file to start from scratch
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign keys for consistency (though not strictly required here)
    cur.execute("PRAGMA foreign_keys = ON;")

    # --------------------------------------------------------------------
    # Create tables
    # --------------------------------------------------------------------
    cur.execute(
        """CREATE TABLE segments (
                segment_id  INTEGER PRIMARY KEY,
                name        TEXT UNIQUE NOT NULL
            );"""
    )

    cur.execute(
        """CREATE TABLE regions (
                region_id   INTEGER PRIMARY KEY,
                name        TEXT UNIQUE NOT NULL
            );"""
    )

    cur.execute(
        """CREATE TABLE currency_rates (
                currency  TEXT NOT NULL,
                year      INTEGER NOT NULL,
                to_usd    REAL NOT NULL,
                PRIMARY KEY (currency, year)
            );"""
    )

    cur.execute(
        """CREATE TABLE sales (
                segment_id      INTEGER NOT NULL,
                region_id       INTEGER NOT NULL,
                year            INTEGER NOT NULL,
                amount_million  REAL NOT NULL,
                currency        TEXT NOT NULL,
                PRIMARY KEY (segment_id, region_id, year),
                FOREIGN KEY (segment_id) REFERENCES segments(segment_id),
                FOREIGN KEY (region_id)  REFERENCES regions(region_id)
            );"""
    )

    # --------------------------------------------------------------------
    # Insert data
    # --------------------------------------------------------------------
    cur.executemany("INSERT INTO segments VALUES (?, ?);", SEGMENTS)
    cur.executemany("INSERT INTO regions  VALUES (?, ?);", REGIONS)
    cur.executemany("INSERT INTO currency_rates VALUES (?, ?, ?);", CURRENCY_RATES)
    cur.executemany("INSERT INTO sales VALUES (?, ?, ?, ?, ?);", SALES_ROWS)

    conn.commit()
    conn.close()

###############################################################################
# CLI Entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Create augmented synthetic finance DB for agentic evaluation")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB to write (default: synthetic_finance.db)")
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
