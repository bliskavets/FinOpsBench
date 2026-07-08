import argparse
import sqlite3
import random
import os

"""
This augmented DB generator introduces several *decoy* concepts so that the
correct information is now hidden behind an additional indirection layer and
stored in a different unit (USD instead of thousands).  The structure is more
realistic and therefore harder for an uninformed agent to traverse.

Schema
------
1. repayment_schedules
   id          INTEGER  PRIMARY KEY
   name        TEXT UNIQUE            -- e.g. "principal_repayments"
   currency    TEXT                   -- all are stored in USD for now
   unit        TEXT                   -- "usd"

2. repayments
   id          INTEGER  PRIMARY KEY
   schedule_id INTEGER  REFERENCES repayment_schedules(id)
   year        TEXT                   -- we keep TEXT to allow "thereafter"
   amount      INTEGER                -- stored in USD (not in thousands)

3. interest_rates  (decoy table – never used for the answer)
   id          INTEGER  PRIMARY KEY
   year        TEXT
   rate_bps    INTEGER

4. capex_forecasts (decoy table – never used for the answer)
   id          INTEGER  PRIMARY KEY
   year        TEXT
   amount      INTEGER

Only the first two tables are necessary for the correct answer, but the others
are added so the DB looks more realistic / harder to search blindly.
"""

###############################################################################
# Helper to make idempotent when the script is re-executed.
###############################################################################


def _drop_tables(cursor):
    cursor.execute("DROP TABLE IF EXISTS capex_forecasts")
    cursor.execute("DROP TABLE IF EXISTS interest_rates")
    cursor.execute("DROP TABLE IF EXISTS repayments")
    cursor.execute("DROP TABLE IF EXISTS repayment_schedules")


def _create_core_tables(cursor):
    cursor.execute(
        """
        CREATE TABLE repayment_schedules (
            id       INTEGER PRIMARY KEY,
            name     TEXT UNIQUE,
            currency TEXT,
            unit     TEXT
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE repayments (
            id          INTEGER PRIMARY KEY,
            schedule_id INTEGER REFERENCES repayment_schedules(id),
            year        TEXT,
            amount      INTEGER   -- stored in USD
        )
        """
    )


def _create_decoy_tables(cursor):
    cursor.execute(
        """
        CREATE TABLE interest_rates (
            id       INTEGER PRIMARY KEY,
            year     TEXT,
            rate_bps INTEGER
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE capex_forecasts (
            id     INTEGER PRIMARY KEY,
            year   TEXT,
            amount INTEGER
        )
        """
    )


def _populate_core_tables(cursor):
    # 1) repayment_schedules
    schedules = [
        (1, "principal_repayments", "USD", "usd"),
        (2, "interest_payments", "USD", "usd"),
    ]
    cursor.executemany(
        "INSERT INTO repayment_schedules (id, name, currency, unit) VALUES (?, ?, ?, ?)",
        schedules,
    )

    # 2) repayments for the *principal_repayments* schedule – values in USD
    principal_rows = [
        (1, 1, "2004", 296_184_000),
        (2, 1, "2005", 357_171_000),
        (3, 1, "2006", 551_539_000),
        (4, 1, "2007", 807_784_000),
        (5, 1, "2008", 378_841_000),
        (6, 1, "thereafter", 1_672_866_000),
    ]
    cursor.executemany(
        "INSERT INTO repayments (id, schedule_id, year, amount) VALUES (?, ?, ?, ?)",
        principal_rows,
    )

    # 3) decoy schedule – random data, irrelevant to the task
    for idx, yr in enumerate(["2004", "2005", "2006", "2007", "2008"], start=20):
        cursor.execute(
            "INSERT INTO repayments (id, schedule_id, year, amount) VALUES (?, ?, ?, ?)",
            (idx, 2, yr, random.randint(10_000_000, 50_000_000)),
        )


def _populate_decoy_tables(cursor):
    # Interest rates (bps = basis points) – completely irrelevant numbers
    for yr in ["2004", "2005", "2006", "2007", "2008"]:
        cursor.execute(
            "INSERT INTO interest_rates (year, rate_bps) VALUES (?, ?)",
            (yr, random.randint(150, 600)),
        )

    # Capex forecasts – decoy
    for yr in ["2004", "2005", "2006", "2007", "2008"]:
        cursor.execute(
            "INSERT INTO capex_forecasts (year, amount) VALUES (?, ?)",
            (yr, random.randint(25_000_000, 125_000_000)),
        )

###############################################################################
# Public entry-point
###############################################################################

def build_db(path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    _drop_tables(cur)
    _create_core_tables(cur)
    _create_decoy_tables(cur)

    _populate_core_tables(cur)
    _populate_decoy_tables(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the SQLite database should be created",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
