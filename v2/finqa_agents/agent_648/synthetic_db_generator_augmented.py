import argparse
import os
import sqlite3
from datetime import datetime, timedelta
import random

"""
This augmented database generator purposefully normalises the original simple
schema into multiple related tables and adds distracting (irrelevant) data so
that an agent needs several hops to retrieve the correct information.

Schema overview (new tables marked *):

companies
---------
company_id  INTEGER  PK
name        TEXT     UNIQUE

investments *
------------
investment_id        INTEGER PK
investor_company_id  INTEGER FK -> companies(company_id)   -- who bought the stake
target_company_id    INTEGER FK -> companies(company_id)   -- company being purchased
close_date           TEXT    ISO-8601 date string

investment_stakes *
-------------------
record_id     INTEGER PK
investment_id INTEGER FK -> investments(investment_id)
stake_percent REAL        -- e.g. 26.0 for 26%

investment_amounts *
--------------------
record_id     INTEGER PK
investment_id INTEGER FK -> investments(investment_id)
amount        REAL        -- numeric value (in millions *unless* currency says otherwise)
currency_code TEXT        -- ISO currency e.g. "USD", "INR"

currencies * (distractor – only needed for non-USD records)
-----------
code         TEXT PK  (e.g. "USD")
fx_to_usd    REAL      multiply amount * fx_to_usd to obtain USD equivalent

The enterprise value for the UTI deal is still obtainable by joining:
  investments -> investment_stakes (percent)
  investments -> investment_amounts (price, currency_code)
and then possibly currencies if conversion were required. For the deal in
question we keep the amount already denominated in USD to keep calculation
simple yet still require the joins.
"""


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            company_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS investments (
            investment_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            investor_company_id  INTEGER NOT NULL,
            target_company_id    INTEGER NOT NULL,
            close_date           TEXT    NOT NULL,
            FOREIGN KEY (investor_company_id) REFERENCES companies(company_id),
            FOREIGN KEY (target_company_id)   REFERENCES companies(company_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS investment_stakes (
            record_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            investment_id INTEGER NOT NULL,
            stake_percent REAL    NOT NULL,
            FOREIGN KEY (investment_id) REFERENCES investments(investment_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS investment_amounts (
            record_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            investment_id INTEGER NOT NULL,
            amount        REAL    NOT NULL,
            currency_code TEXT    NOT NULL,
            FOREIGN KEY (investment_id) REFERENCES investments(investment_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS currencies (
            code      TEXT PRIMARY KEY,
            fx_to_usd REAL NOT NULL
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Seeding utilities
# ---------------------------------------------------------------------------

def insert_company(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("INSERT OR IGNORE INTO companies(name) VALUES (?);", (name,))
    cur.execute("SELECT company_id FROM companies WHERE name = ?;", (name,))
    return cur.fetchone()[0]


def seed_currency_table(cur: sqlite3.Cursor):
    # Some hand-picked FX rates (not factually accurate – just noise).
    rates = {
        "USD": 1.0,
        "INR": 0.012,
        "EUR": 1.1,
        "JPY": 0.009,
    }
    for code, fx in rates.items():
        cur.execute("INSERT OR IGNORE INTO currencies(code, fx_to_usd) VALUES (?, ?);", (code, fx))


def seed_irrelevant_investments(cur: sqlite3.Cursor, investor_id: int, rng: random.Random):
    """Create a bunch of irrelevant investment rows to act as distractions."""

    fake_targets = [
        "ABC FinTech Holdings",
        "Global Infra Partners",
        "Emerging Markets ETF",
        "XYZ Renewable Energy Co",
        "MedTech Innovations Ltd",
    ]
    currencies = ["USD", "EUR", "INR", "JPY"]

    start_date = datetime(2005, 1, 1)
    for target_name in fake_targets:
        target_id = insert_company(cur, target_name)
        # Create between 1-3 rounds for each fake target.
        for _ in range(rng.randint(1, 3)):
            close_dt = start_date + timedelta(days=rng.randint(0, 5000))
            cur.execute(
                """
                INSERT INTO investments(investor_company_id, target_company_id, close_date)
                VALUES (?,?,?);
                """,
                (investor_id, target_id, close_dt.date().isoformat()),
            )
            inv_id = cur.lastrowid
            # random stake between 3% and 40%
            stake = round(rng.uniform(3, 40), 1)
            cur.execute(
                "INSERT INTO investment_stakes(investment_id, stake_percent) VALUES (?,?);",
                (inv_id, stake),
            )
            amount = round(rng.uniform(20, 600), 1)  # value in millions (conceptually)
            currency = rng.choice(currencies)
            cur.execute(
                "INSERT INTO investment_amounts(investment_id, amount, currency_code) VALUES (?,?,?);",
                (inv_id, amount, currency),
            )


# ---------------------------------------------------------------------------
# Main seeding – insert the ACTUAL UTI deal plus noise.
# ---------------------------------------------------------------------------

def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    rng = random.Random(42)  # deterministic noise for reproducibility

    # Primary investor (reporting company)
    investor_id = insert_company(cur, "T. Rowe Price Group")

    # Actual target of interest
    uti_id = insert_company(cur, "UTI Asset Management Company and affiliate")

    # Insert the specific UTI investment (26% for USD 142.4m on 2010-01-20)
    cur.execute(
        """
        INSERT OR IGNORE INTO investments(investor_company_id, target_company_id, close_date)
        VALUES (?,?,?);
        """,
        (investor_id, uti_id, "2010-01-20"),
    )
    # Retrieve the investment_id either just created or pre-existing.
    cur.execute(
        "SELECT investment_id FROM investments WHERE investor_company_id=? AND target_company_id=? AND close_date=?;",
        (investor_id, uti_id, "2010-01-20"),
    )
    uti_investment_id = cur.fetchone()[0]

    # Link stake and amount (if not already present).
    cur.execute(
        "INSERT OR IGNORE INTO investment_stakes(investment_id, stake_percent) VALUES (?, ?);",
        (uti_investment_id, 26.0),
    )
    cur.execute(
        "INSERT OR IGNORE INTO investment_amounts(investment_id, amount, currency_code) VALUES (?,?,?);",
        (uti_investment_id, 142.4, "USD"),
    )

    # Seed FX table & lots of irrelevant data
    seed_currency_table(cur)
    seed_irrelevant_investments(cur, investor_id, rng)

    conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    # Remove any pre-existing database to start fresh each time.
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
