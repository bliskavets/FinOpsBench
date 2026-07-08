"""synthetic_db_generator_augmented.py

Build a *richer* synthetic SQLite database for the Humana-dividend task.
Compared with the minimal version, we now split the single `dividends`
table into several inter-related tables and populate them with extra
companies and many additional (distracting) rows.  The information needed
for the final answer is **still** present but is now two hops away:

1.   dividend_declarations → provides `per_share` and a `declaration_id`
2.   dividend_payments     → provides `aggregate_million` linked through
                             that `declaration_id`

Schema (foreign-key constraints ON):
------------------------------------
companies(
    id              INTEGER PK,
    ticker          TEXT UNIQUE,
    name            TEXT,
    sector          TEXT
)

share_classes(
    id              INTEGER PK,
    company_id      INTEGER FK → companies.id,
    share_class     TEXT,
    shares_out_mil  REAL          – *noise*, not required for the answer
)

dividend_declarations(
    id                  INTEGER PK,
    company_id          INTEGER FK → companies.id,
    declaration_date    TEXT,   -- YYYY-MM-DD
    record_date         TEXT,   -- YYYY-MM-DD
    per_share           REAL
)

dividend_payments(
    id                  INTEGER PK,
    declaration_id      INTEGER FK → dividend_declarations.id,
    payment_date        TEXT,
    aggregate_million   REAL
)

The row that matters
--------------------
Company  : Humana Inc. (ticker HUM)
Declaration ID : 1
• declaration_date 2016-10-26
• record_date      2017-01-12
• per_share        0.29

Payment ID : 1 (points to declaration 1)
• payment_date     2017-01-27
• aggregate_million 43.0

Several dozen irrelevant rows for other companies and dates are inserted
so that agents cannot rely on naïve queries returning a single result.
"""

import argparse
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

# ----------------------------------------------------------------------------
# Helper functions for synthetic data generation
# ----------------------------------------------------------------------------

def random_date(start: date, end: date) -> date:
    """Return a random date between *start* and *end* (inclusive)."""
    delta = end - start
    return start + timedelta(days=random.randint(0, delta.days))


def insert_companies(cur):
    """Insert a small set of publicly-listed companies (incl. Humana)."""
    companies = [
        (1, "HUM", "Humana Inc.", "Health Care"),
        (2, "AET", "Aetna Inc.", "Health Care"),
        (3, "UNH", "UnitedHealth Group Inc.", "Health Care"),
        (4, "WMT", "Walmart Inc.", "Consumer Staples"),
        (5, "MSFT", "Microsoft Corp.", "Information Technology"),
    ]
    cur.executemany("INSERT INTO companies VALUES (?, ?, ?, ?);", companies)


def insert_share_classes(cur):
    """Every company gets at least one share class; numbers are decoys."""
    for company_id in range(1, 6):
        shares_out = random.uniform(100, 900)  # millions
        cur.execute(
            "INSERT INTO share_classes(company_id, share_class, shares_out_mil) VALUES (?, ?, ?);",
            (company_id, "Common", round(shares_out, 2)),
        )


def insert_dividends_for_company(cur, company_id: int, ticker: str):
    """Insert many random dividend declaration / payment pairs for noise."""
    # number of synthetic years of history
    years = list(range(2012, 2024))
    dec_id_start = cur.execute("SELECT IFNULL(MAX(id), 0) FROM dividend_declarations;").fetchone()[0] + 1
    pay_id_start = cur.execute("SELECT IFNULL(MAX(id), 0) FROM dividend_payments;").fetchone()[0] + 1

    declaration_id = dec_id_start
    payment_id = pay_id_start

    for yr in years:
        for qtr in (1, 2, 3, 4):
            # Skip inserting the special Humana 2016-Q4 declaration here;
            # it will be inserted explicitly later.
            if company_id == 1 and yr == 2016 and qtr == 4:
                continue

            declaration_date = date(yr, 1, 1) + timedelta(days=(qtr - 1) * 90 + random.randint(0, 20))
            record_date = declaration_date + timedelta(days=20)
            payment_date = record_date + timedelta(days=15)
            per_share = round(random.uniform(0.2, 1.0), 2)
            aggregate_mil = round(per_share * random.uniform(100, 800), 2)

            # Insert declaration
            cur.execute(
                """INSERT INTO dividend_declarations(id, company_id, declaration_date, record_date, per_share)
                   VALUES (?, ?, ?, ?, ?);""",
                (declaration_id, company_id, declaration_date.isoformat(), record_date.isoformat(), per_share),
            )
            # Insert payment
            cur.execute(
                """INSERT INTO dividend_payments(id, declaration_id, payment_date, aggregate_million)
                   VALUES (?, ?, ?, ?);""",
                (payment_id, declaration_id, payment_date.isoformat(), aggregate_mil),
            )

            declaration_id += 1
            payment_id += 1


def insert_target_humana_dividend(cur):
    """Insert THE dividend declaration/payment pair that contains the answer."""
    # Determine next available IDs
    dec_id = cur.execute("SELECT IFNULL(MAX(id), 0) + 1 FROM dividend_declarations;").fetchone()[0]
    pay_id = cur.execute("SELECT IFNULL(MAX(id), 0) + 1 FROM dividend_payments;").fetchone()[0]

    # Insert declaration (contains per-share 0.29 USD)
    cur.execute(
        """INSERT INTO dividend_declarations(id, company_id, declaration_date, record_date, per_share)
           VALUES (?, ?, ?, ?, ?);""",
        (dec_id, 1, "2016-10-26", "2017-01-12", 0.29),
    )
    # Insert payment (contains aggregate 43 million)
    cur.execute(
        """INSERT INTO dividend_payments(id, declaration_id, payment_date, aggregate_million)
           VALUES (?, ?, ?, ?);""",
        (pay_id, dec_id, "2017-01-27", 43.0),
    )


# ----------------------------------------------------------------------------
# Main entry point – build DB
# ----------------------------------------------------------------------------

def build_database(db_path: str):
    if Path(db_path).exists():
        Path(db_path).unlink()  # start fresh

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    cur = conn.cursor()

    # Create tables
    cur.executescript(
        """
        CREATE TABLE companies (
            id      INTEGER PRIMARY KEY,
            ticker  TEXT    UNIQUE,
            name    TEXT,
            sector  TEXT
        );

        CREATE TABLE share_classes (
            id              INTEGER PRIMARY KEY,
            company_id      INTEGER,
            share_class     TEXT,
            shares_out_mil  REAL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );

        CREATE TABLE dividend_declarations (
            id                  INTEGER PRIMARY KEY,
            company_id          INTEGER,
            declaration_date    TEXT,
            record_date         TEXT,
            per_share           REAL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );

        CREATE TABLE dividend_payments (
            id                  INTEGER PRIMARY KEY,
            declaration_id      INTEGER,
            payment_date        TEXT,
            aggregate_million   REAL,
            FOREIGN KEY(declaration_id) REFERENCES dividend_declarations(id)
        );
        """
    )

    # Populate tables
    insert_companies(cur)
    insert_share_classes(cur)

    # Insert many noisy dividend rows for each company
    for company_id, ticker in [(1, "HUM"), (2, "AET"), (3, "UNH"), (4, "WMT"), (5, "MSFT")]:
        insert_dividends_for_company(cur, company_id, ticker)

    # Insert the **target** Humana dividend (after noise so that we know its IDs)
    insert_target_humana_dividend(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored",
    )
    args = parser.parse_args()

    random.seed(42)  # reproducibility
    build_database(args.output)


if __name__ == "__main__":
    main()
