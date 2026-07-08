import argparse
import sqlite3
from pathlib import Path
import os
import random

"""
synthetic_db_generator_augmented.py

This *augmented* generator builds on the original tiny finance DB but
introduces several additional tables and plenty of distractor data so that an
LM-agent has to navigate a noisier schema.  Nevertheless, the core facts
required to answer the target question (liability balances for year-end 2010 &
2011) are still present *unchanged* in `liabilities_yearly`.

Schema overview (★ marks the tables needed for the shortest correct path)
------------------------------------------------------------------------
★ 1. liabilities_yearly
      year INTEGER PRIMARY KEY
      liability_million REAL NOT NULL
      currency TEXT NOT NULL  -- e.g. "USD" (all core data remains in USD)

★ 2. liability_components
      year INTEGER
      component TEXT  -- e.g. "Residential", "HomeEquity", etc.
      amount_million REAL
      FOREIGN KEY(year) REFERENCES liabilities_yearly(year)

  3. liability_meta (noise/colour, unchanged from the simple DB)
      year INTEGER
      note TEXT

  4. economic_indicators (irrelevant for the task but plausible)
      year INTEGER
      gdp_growth REAL,
      unemployment_rate REAL

  5. currency_rates (irrelevant – adds temptation to convert FX)
      year INTEGER,
      currency TEXT,
      rate_to_usd REAL  -- average annual FX rate

The agent *could* compute the totals via a more convoluted path by summing
rows in `liability_components`, but the fastest approach is still to query
`liabilities_yearly` through the abstractions exposed in tools_augmented.py.
"""

# ---------------------------------------------------------------------------
# Helper data pools for randomised filler values
# ---------------------------------------------------------------------------
NOTES = [
    "pre-crisis stabilisation phase",
    "portfolio wind-down impact",
    "management overlay adjustment",
    "methodology refinement",
    "re-assessment under new IFRS guidance",
]

COMPONENTS = [
    ("Residential", 0.65),   # percentage split guidelines (used for noise)
    ("HomeEquity", 0.25),
    ("Other", 0.10),
]

CURRENCIES = ["USD", "EUR", "GBP"]

random.seed(42)  # reproducibility

# ---------------------------------------------------------------------------
# Functions constructing the DB
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # --- Core table (still essential) ---
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS liabilities_yearly (
            year INTEGER PRIMARY KEY,
            liability_million REAL NOT NULL,
            currency TEXT NOT NULL
        );
        """
    )

    # --- Breakdown by component (can be used as an alternate path) ---
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS liability_components (
            year INTEGER,
            component TEXT,
            amount_million REAL,
            FOREIGN KEY(year) REFERENCES liabilities_yearly(year)
        );
        """
    )

    # --- Noise tables (meta / economics / FX) ---
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS liability_meta (
            year INTEGER,
            note TEXT,
            FOREIGN KEY(year) REFERENCES liabilities_yearly(year)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS economic_indicators (
            year INTEGER,
            gdp_growth REAL,
            unemployment_rate REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS currency_rates (
            year INTEGER,
            currency TEXT,
            rate_to_usd REAL,
            PRIMARY KEY(year, currency)
        );
        """
    )

    conn.commit()


def insert_liabilities(conn: sqlite3.Connection):
    """Populate liabilities_yearly with the critical values plus noise."""

    # Core years + a handful of distractor years before/after
    data = {
        2008: 310.0,
        2009: 295.0,
        2010: 294.0,  # <- denominator (keep exact)
        2011: 130.0,  # <- numerator (keep exact)
        2012: 120.0,
        2013: 125.0,
        2014: 118.0,
    }

    for year, amount in data.items():
        currency = "USD"  # keep all balances in USD for simplicity
        conn.execute(
            "INSERT OR REPLACE INTO liabilities_yearly(year, liability_million, currency) VALUES (?, ?, ?);",
            (year, amount, currency),
        )
    conn.commit()


def insert_components(conn: sqlite3.Connection):
    """Break each yearly liability into components following fixed random splits.
    Totals are *forced* to match the amount in liabilities_yearly.
    """
    cur = conn.cursor()
    cur.execute("SELECT year, liability_million FROM liabilities_yearly;")
    rows = cur.fetchall()

    for year, total in rows:
        # Slightly randomise splits while ensuring they sum to the total
        remaining = total
        splits = []
        for comp, guideline in COMPONENTS[:-1]:
            # vary guideline ±5%
            pct = guideline + random.uniform(-0.05, 0.05)
            amt = round(total * pct, 2)
            remaining -= amt
            splits.append((comp, amt))
        # Last component gets the remainder to make the math exact
        splits.append((COMPONENTS[-1][0], round(remaining, 2)))

        # Insert into DB
        conn.executemany(
            "INSERT INTO liability_components(year, component, amount_million) VALUES (?, ?, ?);",
            [(year, comp, amt) for comp, amt in splits],
        )
    conn.commit()


def insert_meta(conn: sqlite3.Connection):
    for year in range(2008, 2015):
        note = random.choice(NOTES)
        conn.execute(
            "INSERT INTO liability_meta(year, note) VALUES (?, ?);",
            (year, note),
        )
    conn.commit()


def insert_economic_indicators(conn: sqlite3.Connection):
    for year in range(2008, 2015):
        gdp = round(random.uniform(-2.5, 4.0), 2)
        unemp = round(random.uniform(3.5, 10.0), 2)
        conn.execute(
            "INSERT INTO economic_indicators(year, gdp_growth, unemployment_rate) VALUES (?, ?, ?);",
            (year, gdp, unemp),
        )
    conn.commit()


def insert_currency_rates(conn: sqlite3.Connection):
    for year in range(2008, 2015):
        # USD baseline
        conn.execute(
            "INSERT OR REPLACE INTO currency_rates(year, currency, rate_to_usd) VALUES (?, ?, 1.0);",
            (year, "USD"),
        )
        # EUR & GBP pseudo-random rates
        eur_rate = round(random.uniform(1.1, 1.4), 3)
        gbp_rate = round(random.uniform(1.3, 1.7), 3)
        conn.executemany(
            "INSERT OR REPLACE INTO currency_rates(year, currency, rate_to_usd) VALUES (?, ?, ?);",
            [
                (year, "EUR", eur_rate),
                (year, "GBP", gbp_rate),
            ],
        )
    conn.commit()

# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite DB file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    if db_path.parent:
        os.makedirs(db_path.parent, exist_ok=True)

    # Remove existing DB to start fresh during regeneration
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        insert_liabilities(conn)
        insert_components(conn)
        insert_meta(conn)
        insert_economic_indicators(conn)
        insert_currency_rates(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic finance DB created at {db_path}")


if __name__ == "__main__":
    main()