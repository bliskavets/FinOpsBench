import argparse
import random
import sqlite3
from datetime import datetime, timedelta

"""
synthetic_db_generator_augmented.py
----------------------------------
This **augmented** version of the database generator purposely produces a
richer and more convoluted schema than the minimal database created in
`synthetic_db_generator.py`.  The additional tables / rows make the problem
space noisier for an agent while *still* keeping a clean path to the
information required to answer the original question:

    "What was the difference in total impact between 2014 and 2015, in
    millions?"

Main design choices for added complexity
----------------------------------------
1.  Currency normalisation:  Instead of storing facts directly under
    currency names we introduce a `currencies` dimension table that
    assigns an integer `id` to each currency.  This forces an agent to
    reason via joins (abstracted away by the higher-level tools).

2.  Fact table with distractors:  The primary data lives in
    `impact_by_currency_year`, which now contains *many* rows that are
    irrelevant (extra currencies, extra years, random values).  Only the
    rows for the four target currencies and the years 2014-2016 are
    relevant.

3.  Pre-computed totals (easy but potentially misleading):  A helper
    table `yearly_totals` stores total impact numbers for *all* years,
    including our target ones.  While an agent *could* query this table
    directly, its presence is meant to simulate a real corporate
    warehouse where redundant metrics co-exist.

4.  Irrelevant tables:  `exchange_rates` and `noise_transactions` are
    included solely to increase schema size and entice careless agents to
    follow useless trails.

The correct answer (difference = -1) is still obtainable by summing the
per-currency impacts for 2014 and 2015.
"""

###############################################################################
# Helper data
###############################################################################
TARGET_CURRENCIES = [
    (1, "GBP", "Pound Sterling"),
    (2, "EUR", "Euro"),
    (3, "BRL", "Brazilian Real"),
    (4, "INR", "Indian Rupee"),
]

# Per-currency impacts as extracted from the narrative (values in millions)
IMPACTS = {
    2014: {"GBP": 31, "EUR": 30, "BRL": 38, "INR": 8},
    2015: {"GBP": 34, "EUR": 33, "BRL": 29, "INR": 10},
    2016: {"GBP": 47, "EUR": 38, "BRL": 32, "INR": 12},
}

###############################################################################
# Database builder
###############################################################################

def build_schema(cur: sqlite3.Cursor):
    """Create all tables for the augmented schema."""
    # Dimension – currencies
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS currencies (
            id      INTEGER PRIMARY KEY,
            code    TEXT UNIQUE NOT NULL,
            name    TEXT NOT NULL
        );
        """
    )

    # Fact – impact figures (many-to-one to currencies)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS impact_by_currency_year (
            currency_id INTEGER NOT NULL REFERENCES currencies(id),
            year        INTEGER NOT NULL,
            impact      INTEGER NOT NULL,         -- in millions
            last_update TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (currency_id, year)
        );
        """
    )

    # Helper / potentially misleading pre-aggregated totals
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS yearly_totals (
            year   INTEGER PRIMARY KEY,
            impact INTEGER NOT NULL            -- in millions
        );
        """
    )

    # Completely irrelevant but realistic looking tables (noise)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS exchange_rates (
            date         DATE,
            currency_id  INTEGER,
            usd_rate     REAL,
            PRIMARY KEY (date, currency_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS noise_transactions (
            tx_id          TEXT PRIMARY KEY,
            currency_id    INTEGER,
            amount_local   REAL,
            booking_date   DATE
        );
        """
    )


def populate_reference(cur: sqlite3.Cursor):
    """Insert reference data for currencies."""
    cur.executemany(
        "INSERT OR IGNORE INTO currencies (id, code, name) VALUES (?, ?, ?);",
        TARGET_CURRENCIES,
    )

    # A couple of extra currencies to clutter the lookup tables
    extra = [
        (10, "JPY", "Japanese Yen"),
        (11, "AUD", "Australian Dollar"),
        (12, "CAD", "Canadian Dollar"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO currencies (id, code, name) VALUES (?, ?, ?);",
        extra,
    )


def populate_impacts(cur: sqlite3.Cursor):
    """Insert the impact metrics, along with lots of irrelevant rows."""
    # Insert the real, relevant rows first
    for year, by_currency in IMPACTS.items():
        for code, impact in by_currency.items():
            cur.execute(
                "INSERT OR REPLACE INTO impact_by_currency_year (currency_id, year, impact) "
                "SELECT id, ?, ? FROM currencies WHERE code = ?;",
                (year, impact, code),
            )

    # Insert random noise rows for fake currencies & years to distract
    random.seed(42)
    noise_years = [2012, 2013, 2017, 2018]
    currency_codes = ["JPY", "AUD", "CAD"]

    for year in noise_years:
        for code in currency_codes:
            impact = random.randint(20, 150)
            cur.execute(
                "INSERT OR IGNORE INTO impact_by_currency_year (currency_id, year, impact) "
                "SELECT id, ?, ? FROM currencies WHERE code = ?;",
                (year, impact, code),
            )



def populate_yearly_totals(cur: sqlite3.Cursor):
    """Pre-compute yearly totals for **all** years in the fact table."""
    cur.execute(
        "INSERT OR REPLACE INTO yearly_totals (year, impact) "
        "SELECT year, SUM(impact) FROM impact_by_currency_year GROUP BY year;"
    )


def populate_exchange_rates(cur: sqlite3.Cursor):
    """Generate dummy FX rates for one year period as irrelevant data."""
    currency_ids = [row[0] for row in cur.execute("SELECT id FROM currencies;")]
    start = datetime(2014, 1, 1)
    for i in range(365):
        day = start + timedelta(days=i)
        for cid in currency_ids:
            rate = round(random.uniform(0.5, 1.5), 4)
            cur.execute(
                "INSERT OR IGNORE INTO exchange_rates (date, currency_id, usd_rate) VALUES (?, ?, ?);",
                (day.date().isoformat(), cid, rate),
            )


def populate_noise_transactions(cur: sqlite3.Cursor):
    """Insert a small set of meaningless transaction rows."""
    for i in range(100):
        tx_id = f"TX-{i:05d}"
        currency_id = random.randint(1, 12)
        amount = round(random.uniform(100, 10000), 2)
        date = datetime(2015, 1, 1) + timedelta(days=random.randint(0, 365))
        cur.execute(
            "INSERT OR IGNORE INTO noise_transactions (tx_id, currency_id, amount_local, booking_date) "
            "VALUES (?, ?, ?, ?);",
            (tx_id, currency_id, amount, date.date().isoformat()),
        )

###############################################################################
# Public API
###############################################################################

def build_db(path: str = "synthetic_finance.db"):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    build_schema(cur)
    populate_reference(cur)
    populate_impacts(cur)
    populate_yearly_totals(cur)
    populate_exchange_rates(cur)
    populate_noise_transactions(cur)

    conn.commit()
    conn.close()


###############################################################################
# CLI
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written")
    args = parser.parse_args()

    build_db(args.output)
    print(f"Augmented synthetic DB has been written to {args.output}")


if __name__ == "__main__":
    main()