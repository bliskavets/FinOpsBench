import argparse
import os
import sqlite3
import random

"""
synthetic_db_generator_augmented.py
-----------------------------------
Builds a *richer* SQLite database than the minimal one created in the base
version.  The goal is to increase the amount of data and the number of tables
so that an agent has to navigate a slightly more complex schema while the
information required to solve the task is still present.

Schema (high-level)
===================
1. categories
   id          INTEGER  PRIMARY KEY
   name        TEXT     UNIQUE NOT NULL
   description TEXT

2. rollforward
   year        INTEGER  NOT NULL
   category_id INTEGER  NOT NULL  REFERENCES categories(id)
   amount      REAL     NOT NULL  -- in millions, natural sign
   PRIMARY KEY(year, category_id)

3. misc_exchange_rates        -- purely distractor data, never used
   currency     TEXT  NOT NULL
   year         INTEGER  NOT NULL
   avg_rate_usd REAL
   PRIMARY KEY(currency, year)

4. audit_status               -- distractor data as well
   jurisdiction  TEXT
   tax_year      INTEGER
   status        TEXT   -- e.g. "open", "closed"

Only the first two tables are necessary for the computation; the latter two
are included to add noise.
"""

###############################################################################
# Utility helpers
###############################################################################

def _ensure_dir(path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)


def _execute_script(conn: sqlite3.Connection, script: str):
    """Execute multiple SQL statements inside a single transaction."""
    cur = conn.cursor()
    cur.executescript(script)
    conn.commit()


def _insert_categories(conn: sqlite3.Connection):
    categories = [
        ("balance_at_jan_1", "Opening balance – Balance at 1 January"),
        ("additions_current_year", "Additions for current-year tax positions"),
        ("additions_prior_years", "Additions for tax positions of prior years"),
        ("reductions_prior_years", "Reductions for tax positions of prior years"),
        ("foreign_currency_translation", "Effects of foreign currency translation"),
        ("settlements", "Settlements with taxing authorities"),
        ("lapse_statute_limitations", "Lapse of statute of limitations"),
        ("balance_at_dec_31", "Ending balance – Balance at 31 December"),
        # extra noise categories (never needed for the answer)
        ("reclassifications", "Reclassifications between accounts"),
        ("other", "Miscellaneous adjustments not material individually"),
    ]
    conn.executemany(
        "INSERT INTO categories (name, description) VALUES (?, ?);",
        categories,
    )
    conn.commit()


def _cat_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.execute("SELECT id FROM categories WHERE name = ?;", (name,))
    row = cur.fetchone()
    if row is None:
        raise KeyError(f"Category '{name}' not found – programming error in generator.")
    return row[0]


def _insert_rollforward_data(conn: sqlite3.Connection):
    """Populate the rollforward table for 2015-2017 with both true and noise data."""
    # True figures taken from the scenario.
    true_rows = [
        # 2015
        (2015, "balance_at_jan_1", 384),
        (2015, "additions_current_year", 2),
        (2015, "additions_prior_years", 12),
        (2015, "reductions_prior_years", -7),
        (2015, "foreign_currency_translation", -3),
        (2015, "settlements", -17),
        (2015, "lapse_statute_limitations", -7),
        (2015, "balance_at_dec_31", 364),
        # 2016
        (2016, "balance_at_jan_1", 364),
        (2016, "additions_current_year", 2),
        (2016, "additions_prior_years", 1),
        (2016, "reductions_prior_years", -1),
        (2016, "foreign_currency_translation", 0),
        (2016, "settlements", -13),
        (2016, "lapse_statute_limitations", -1),
        (2016, "balance_at_dec_31", 352),
        # 2017
        (2017, "balance_at_jan_1", 352),
        (2017, "additions_current_year", 2),
        (2017, "additions_prior_years", 2),
        (2017, "reductions_prior_years", -5),
        (2017, "foreign_currency_translation", 0),
        (2017, "settlements", 0),
        (2017, "lapse_statute_limitations", -1),
        (2017, "balance_at_dec_31", 348),
    ]

    # Generate some random noise rows for years 2012-2014 & 2018-2019, NOT used.
    noise_years = list(range(2012, 2015)) + list(range(2018, 2020))
    noise_categories = [
        "balance_at_jan_1",
        "additions_current_year",
        "additions_prior_years",
        "reductions_prior_years",
        "foreign_currency_translation",
        "settlements",
        "lapse_statute_limitations",
        "balance_at_dec_31",
        "reclassifications",
        "other",
    ]

    noise_rows = []
    for yr in noise_years:
        for cat in noise_categories:
            # Fabricate plausible, but irrelevant, numbers in a wide range.
            val = random.randint(-25, 400)
            noise_rows.append((yr, cat, val))

    all_rows = true_rows + noise_rows

    # Translate category names into ids.
    rows_with_ids = []
    for yr, cat_name, amount in all_rows:
        cid = _cat_id(conn, cat_name)
        rows_with_ids.append((yr, cid, float(amount)))

    conn.executemany(
        "INSERT INTO rollforward (year, category_id, amount) VALUES (?, ?, ?);",
        rows_with_ids,
    )
    conn.commit()


def _insert_misc_data(conn: sqlite3.Connection):
    """Insert irrelevant / distractor data in auxiliary tables."""
    # Exchange rates – purely fluff
    currencies = ["EUR", "GBP", "BRL", "MXN"]
    for yr in range(2012, 2020):
        rows = [(ccy, yr, round(random.uniform(0.2, 1.5), 3)) for ccy in currencies]
        conn.executemany(
            "INSERT INTO misc_exchange_rates (currency, year, avg_rate_usd) VALUES (?, ?, ?);",
            rows,
        )

    # Tax audit status – more fluff
    jurisdictions = ["US", "Brazil", "UK", "Mexico", "Chile"]
    statuses = ["open", "closed", "fieldwork", "appeal"]
    for yr in range(2008, 2018):
        rows = [
            (j, yr, random.choice(statuses)) for j in jurisdictions
        ]
        conn.executemany(
            "INSERT INTO audit_status (jurisdiction, tax_year, status) VALUES (?, ?, ?);",
            rows,
        )
    conn.commit()

###############################################################################
# Main database builder
###############################################################################

def build_database(db_path: str):
    _ensure_dir(db_path)
    if os.path.exists(db_path):
        os.remove(db_path)  # recreate from scratch for idempotency

    with sqlite3.connect(db_path) as conn:
        # Enable foreign keys for safety.
        conn.execute("PRAGMA foreign_keys = ON;")

        # ------------------------------------------------------------------
        # Schema creation
        # ------------------------------------------------------------------
        _execute_script(
            conn,
            """
            DROP TABLE IF EXISTS rollforward;
            DROP TABLE IF EXISTS categories;
            DROP TABLE IF EXISTS misc_exchange_rates;
            DROP TABLE IF EXISTS audit_status;

            CREATE TABLE categories (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT    UNIQUE NOT NULL,
                description TEXT
            );

            CREATE TABLE rollforward (
                year        INTEGER NOT NULL,
                category_id INTEGER NOT NULL REFERENCES categories(id),
                amount      REAL    NOT NULL,
                PRIMARY KEY (year, category_id)
            );

            -- Auxiliary / distractor tables
            CREATE TABLE misc_exchange_rates (
                currency     TEXT    NOT NULL,
                year         INTEGER NOT NULL,
                avg_rate_usd REAL,
                PRIMARY KEY (currency, year)
            );

            CREATE TABLE audit_status (
                jurisdiction TEXT,
                tax_year     INTEGER,
                status       TEXT
            );
            """,
        )

        # ------------------------------------------------------------------
        # Data population
        # ------------------------------------------------------------------
        _insert_categories(conn)
        _insert_rollforward_data(conn)
        _insert_misc_data(conn)

###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination .db file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"[augmented] Synthetic database written to {args.output}")


if __name__ == "__main__":
    main()
