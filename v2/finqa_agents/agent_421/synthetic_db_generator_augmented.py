import argparse
import sqlite3
from pathlib import Path
from random import uniform, randint, seed

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script builds an *augmented* version of the synthetic finance database.  The
schema is deliberately more complex than in the basic environment to increase
the reasoning hops needed by an agent.

Tables
======
1. interest_payments_yearly
       year            INTEGER PRIMARY KEY
       amount_million  REAL
   –  Contains a *subset* of yearly interest-payment figures (2008 & 2009).  The
      2010 value is *omitted* here so a solver has to fall back to the quarterly
      breakdown to obtain it.

2. interest_payments_quarterly
       year            INTEGER
       quarter         INTEGER  CHECK(quarter BETWEEN 1 AND 4)
       amount_million  REAL
       PRIMARY KEY (year, quarter)
   –  Holds quarterly interest payments for 2008-2010.  Summing the four
      quarters for 2010 yields the value required by the task.

3. financial_statement_items
       year            INTEGER
       item            TEXT
       value_million   REAL
       PRIMARY KEY (year, item)
   –  A catch-all table with assorted financial metrics used only as distractors.

4. debt_issuances
       id              INTEGER PRIMARY KEY
       issue_date      TEXT      -- ISO YYYY-MM-DD
       amount_million  REAL
       coupon_percent  REAL
       maturity_year   INTEGER
   –  Additional noise; not relevant to the answer but mimics real filings.

Rationale for complexity
------------------------
•   The information required to compute the projection (2009 & 2010 interest
    payments) is split across two tables, forcing an agent to discover multiple
    tools / hops.
•   Extra tables and rows provide tempting—but irrelevant—data intended to make
    shallow heuristics stumble.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS interest_payments_yearly (
            year            INTEGER PRIMARY KEY,
            amount_million  REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS interest_payments_quarterly (
            year            INTEGER,
            quarter         INTEGER CHECK(quarter BETWEEN 1 AND 4),
            amount_million  REAL,
            PRIMARY KEY (year, quarter)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_statement_items (
            year            INTEGER,
            item            TEXT,
            value_million   REAL,
            PRIMARY KEY (year, item)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS debt_issuances (
            id              INTEGER PRIMARY KEY,
            issue_date      TEXT,
            amount_million  REAL,
            coupon_percent  REAL,
            maturity_year   INTEGER
        );
        """
    )

    conn.commit()


#############################
# Seed-data helpers         #
#############################

def insert_interest_yearly(conn: sqlite3.Connection):
    # Only 2008 and 2009 are present here; 2010 intentionally absent.
    yearly = [
        (2008, 228.0),
        (2009, 201.0),
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO interest_payments_yearly (year, amount_million) VALUES (?, ?);",
        yearly,
    )
    conn.commit()


def insert_interest_quarterly(conn: sqlite3.Connection):
    # Deterministic but realistic quarterly splits.
    data = []
    # 2008 total 228  ⇒  57, 58, 56, 57
    data.extend([(2008, 1, 57.0), (2008, 2, 58.0), (2008, 3, 56.0), (2008, 4, 57.0)])
    # 2009 total 201  ⇒  55, 51, 47, 48
    data.extend([(2009, 1, 55.0), (2009, 2, 51.0), (2009, 3, 47.0), (2009, 4, 48.0)])
    # 2010 total 189 ⇒  50, 48, 46, 45
    data.extend([(2010, 1, 50.0), (2010, 2, 48.0), (2010, 3, 46.0), (2010, 4, 45.0)])

    conn.executemany(
        "INSERT OR REPLACE INTO interest_payments_quarterly (year, quarter, amount_million) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def insert_financial_items(conn: sqlite3.Connection):
    # A smattering of unrelated metrics to act as distractors.
    other_items = [
        (2008, "revenue", 15200.0),
        (2008, "net_income", 1100.0),
        (2009, "revenue", 14050.0),
        (2009, "net_income", 950.0),
        (2010, "revenue", 14980.0),
        (2010, "net_income", 1025.0),
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO financial_statement_items (year, item, value_million) VALUES (?, ?, ?);",
        other_items,
    )
    conn.commit()


def insert_debt_issuances(conn: sqlite3.Connection):
    seed(42)  # For reproducibility of random distractor data
    issuances = []
    for i in range(1, 11):
        issue_year = randint(2005, 2012)
        issuances.append(
            (
                i,
                f"{issue_year}-{randint(1,12):02d}-{randint(1,28):02d}",
                round(uniform(50, 1000), 1),  # amount
                round(uniform(1.0, 8.0), 2),   # coupon
                issue_year + randint(3, 30),   # maturity
            )
        )

    conn.executemany(
        """
        INSERT OR REPLACE INTO debt_issuances
            (id, issue_date, amount_million, coupon_percent, maturity_year)
        VALUES (?, ?, ?, ?, ?);
        """,
        issuances,
    )
    conn.commit()


def populate_database(conn: sqlite3.Connection):
    insert_interest_yearly(conn)
    insert_interest_quarterly(conn)
    insert_financial_items(conn)
    insert_debt_issuances(conn)


#############################
# Entry point               #
#############################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database to create.",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_database(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
