import argparse
import sqlite3
import random
from datetime import datetime

"""
synthetic_db_generator_augmented.py

Creates a richer / noisier version of the synthetic SQLite database that
contains everything needed (and plenty that is not needed) to answer the
question:
    "What percentage of total maturities of debt come due after 2019?"

The purpose of this *augmented* database is to increase the amount of
irrelevant information and to split the core information across multiple
tables so that an agent must perform a multi-hop reasoning chain (via the
supplied tool layer) in order to succeed.

Schema overview
---------------
1. debt_maturities_yearly
       year INTEGER PRIMARY KEY, -- single numeric calendar year
       amount INTEGER            -- amount in millions

2. debt_maturities_buckets
       label TEXT PRIMARY KEY,   -- e.g. "thereafter", "2020-2024"
       amount INTEGER            -- amount in millions
       from_year INTEGER,        -- starting calendar year covered by bucket
       to_year   INTEGER         -- ending calendar year (NULL means open-ended)

3. debt_maturities_totals
       name   TEXT PRIMARY KEY,  -- e.g. "grand_total"
       amount INTEGER            -- amount in millions

4. interest_rates_yearly  (COMPLETELY IRRELEVANT FOR THE TASK)
       year INTEGER PRIMARY KEY,
       rate REAL                -- weighted average interest rate

5. director_equity_grants  (ALSO IRRELEVANT)
       grant_id INTEGER PRIMARY KEY,
       director_name TEXT,
       shares INTEGER,
       grant_date TEXT,
       fair_value REAL

Only the combination of (1), (2) and (3) is *actually* needed, but the
extra noise forces an agentic model to rely on the designed tool API
rather than naïvely crawling the whole DB.
"""

# ---------------------------------------------------------------------------
# Constants – core numbers taken from the original scenario
# ---------------------------------------------------------------------------

YEARLY_MATURITIES = {
    2015: 2717,
    2016: 1684,
    2017: 3059,
    2018: 2328,
    2019: 2819,
    # We purposefully inject a few additional post-2019 rows *with zero
    # value* to mislead a shallow approach while keeping the grand total
    # unchanged.
    2020: 0,
    2021: 0,
    2022: 0,
    2023: 0,
    2024: 0,
}

BUCKET_MATURITIES = {
    # label          amount  from  to
    "thereafter":   (28422, 2025, None),
    # a decoy bucket that nevertheless sums to zero so it does not disturb
    # the correct answer
    "2020-2024":    (0,     2020, 2024),
}

GRAND_TOTAL = 41029  # = sum(YEARLY_MATURITIES.values()) + 28422

# ---------------------------------------------------------------------------
# Helper functions to build and populate the database
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Core tables
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS debt_maturities_yearly (
            year INTEGER PRIMARY KEY,
            amount INTEGER
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS debt_maturities_buckets (
            label TEXT PRIMARY KEY,
            amount INTEGER,
            from_year INTEGER,
            to_year INTEGER  -- NULL => open-ended
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS debt_maturities_totals (
            name TEXT PRIMARY KEY,
            amount INTEGER
        );
        """
    )

    # Irrelevant distraction tables
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS interest_rates_yearly (
            year INTEGER PRIMARY KEY,
            rate REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS director_equity_grants (
            grant_id INTEGER PRIMARY KEY,
            director_name TEXT,
            shares INTEGER,
            grant_date TEXT,
            fair_value REAL
        );
        """
    )

    conn.commit()


def populate_core_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Yearly maturities
    cur.executemany(
        "INSERT OR REPLACE INTO debt_maturities_yearly(year, amount) VALUES(?, ?);",
        YEARLY_MATURITIES.items(),
    )

    # Bucket maturities
    cur.executemany(
        "INSERT OR REPLACE INTO debt_maturities_buckets(label, amount, from_year, to_year) "
        "VALUES(?, ?, ?, ?);",
        [(lbl, amt, frm, to) for lbl, (amt, frm, to) in BUCKET_MATURITIES.items()],
    )

    # Grand total row
    cur.execute(
        "INSERT OR REPLACE INTO debt_maturities_totals(name, amount) VALUES(?, ?);",
        ("grand_total", GRAND_TOTAL),
    )

    conn.commit()


def populate_noise(conn: sqlite3.Connection):
    """Fill irrelevant tables with random but plausible-looking data."""
    cur = conn.cursor()

    # Interest rates for 2012-2024
    for yr in range(2012, 2025):
        rate = round(random.uniform(4.75, 5.50), 2)
        cur.execute(
            "INSERT OR REPLACE INTO interest_rates_yearly(year, rate) VALUES(?, ?);",
            (yr, rate),
        )

    # A handful of equity grants to non-employee directors
    director_names = [
        "A. Smith",
        "B. Johnson",
        "C. Williams",
        "D. Brown",
        "E. Jones",
    ]
    grant_id = 1
    for yr in (2012, 2013, 2014):
        for name in director_names:
            shares = random.randint(5000, 7000)
            grant_date = f"{yr}-01-15"
            fair_value = round(shares * random.uniform(30, 35), 2)
            cur.execute(
                """
                INSERT OR REPLACE INTO director_equity_grants
                    (grant_id, director_name, shares, grant_date, fair_value)
                VALUES(?, ?, ?, ?, ?);
                """,
                (grant_id, name, shares, grant_date, fair_value),
            )
            grant_id += 1

    conn.commit()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_core_data(conn)
        populate_noise(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
