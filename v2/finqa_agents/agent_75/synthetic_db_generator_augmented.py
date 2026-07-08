import argparse
import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

"""synthetic_db_generator_augmented.py

Builds a richer SQLite database representing multiple companies and their
historical dividend actions.  Only one of the companies (“Acme Corp” – ticker
ACM) is relevant for answering the target question, but several additional
companies and many extra dividend rows are inserted to create distractors.

Schema
------
companies
    id INTEGER PRIMARY KEY
    name TEXT NOT NULL
    ticker TEXT NOT NULL UNIQUE

dividends
    id INTEGER PRIMARY KEY
    company_id INTEGER NOT NULL  -- FK → companies.id
    amount_per_share REAL NOT NULL
    declaration_date TEXT NOT NULL   -- “Month DD YYYY”
    record_date TEXT NOT NULL
    payment_date TEXT NOT NULL
    FOREIGN KEY (company_id) REFERENCES companies(id)

Some utility functions are included to populate the database with pseudo-random
noise dividends for the irrelevant companies so that the agent cannot directly
infer the correct answer from a tiny dataset.
"""

# ---------------------------------------------------------------------------
# Constants for deterministic synthetic data generation
# ---------------------------------------------------------------------------
RNG = random.Random(42)  # reproducible

COMPANIES = [
    (1, "Acme Corp", "ACM"),  # the company from the scenario
    (2, "Globex Industries", "GLB"),
    (3, "Initech", "INT"),
    (4, "Umbrella Holdings", "UMB"),
]

# Dividends that matter for ACM (pulled from scenario’s table)
ACM_DIVIDENDS = [
    # amount, declaration, record, payment
    (0.0425, "february 12 2014", "february 25 2014", "march 10 2014"),
    (0.0425, "may 8 2014", "may 27 2014", "june 10 2014"),
    (0.0425, "july 31 2014", "august 25 2014", "september 10 2014"),
    (0.0675, "november 6 2014", "november 25 2014", "december 10 2014"),
]

# Helper – create random date strings around a base year for noise data
_MONTHS = [
    "january", "february", "march", "april", "may", "june",
    "july", "august", "september", "october", "november", "december",
]

def _rand_date(year: int) -> str:
    month = RNG.choice(_MONTHS)
    day = RNG.randint(1, 28)  # keep it simple
    return f"{month} {day:02d} {year}"


def _generate_noise_dividends() -> list[tuple]:
    """Create a bunch of irrelevant dividend rows for GLB/INT/UMB."""
    rows: list[tuple] = []
    for comp_id in (2, 3, 4):
        for yr in (2013, 2014, 2015):
            for _ in range(RNG.randint(1, 3)):
                amount = round(RNG.uniform(0.01, 0.15), 4)
                decl = _rand_date(yr)
                # ensure record date ≥ declaration date by adding up to 14 days
                decl_dt = datetime.strptime(decl.capitalize(), "%B %d %Y")
                rec_dt = decl_dt + timedelta(days=RNG.randint(0, 14))
                pay_dt = rec_dt + timedelta(days=RNG.randint(10, 30))

                rec = rec_dt.strftime("%B %d %Y").lower()
                pay = pay_dt.strftime("%B %d %Y").lower()
                rows.append((comp_id, amount, decl, rec, pay))
    return rows


# ---------------------------------------------------------------------------
# Database builder
# ---------------------------------------------------------------------------
DDL = """
BEGIN TRANSACTION;
CREATE TABLE IF NOT EXISTS companies (
    id      INTEGER PRIMARY KEY,
    name    TEXT NOT NULL,
    ticker  TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS dividends (
    id INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL,
    amount_per_share REAL NOT NULL,
    declaration_date TEXT NOT NULL,
    record_date TEXT NOT NULL,
    payment_date TEXT NOT NULL,
    FOREIGN KEY (company_id) REFERENCES companies(id)
);
COMMIT;
"""


def build_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # start fresh

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.executescript(DDL)

    # Insert companies
    cur.executemany("INSERT INTO companies(id, name, ticker) VALUES (?, ?, ?);", COMPANIES)

    # Insert ACM dividends (company_id = 1)
    cur.executemany(
        """
        INSERT INTO dividends (company_id, amount_per_share, declaration_date, record_date, payment_date)
        VALUES (1, ?, ?, ?, ?);
        """,
        ACM_DIVIDENDS,
    )

    # Insert noisy dividends for other firms
    noise_rows = _generate_noise_dividends()
    cur.executemany(
        """
        INSERT INTO dividends (company_id, amount_per_share, declaration_date, record_date, payment_date)
        VALUES (?, ?, ?, ?, ?);
        """,
        noise_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite DB file to create")
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
