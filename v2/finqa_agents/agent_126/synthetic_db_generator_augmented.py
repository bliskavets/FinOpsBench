import argparse
import os
import sqlite3

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a more elaborate SQLite database that still contains all
information required to answer the question, but scatters that
information across multiple tables and mixes in a few distracting
relations/rows to increase reasoning complexity.

Schema (simplified description)
-------------------------------
companies
    id                  INTEGER PRIMARY KEY
    name                TEXT UNIQUE NOT NULL

# --- Information actually needed to compute the answer ---
dividend_totals            -- one row per (company, year)
    id                  INTEGER PRIMARY KEY
    company_id          INTEGER NOT NULL  REFERENCES companies(id)
    fiscal_year         INTEGER NOT NULL
    amount_billion_usd  REAL    NOT NULL      -- e.g. 2.0  for $2.0 billion

per_share_dividends        -- one row per (company, year)
    id                  INTEGER PRIMARY KEY
    company_id          INTEGER NOT NULL  REFERENCES companies(id)
    fiscal_year         INTEGER NOT NULL
    cash_dividend_usd   REAL    NOT NULL      -- e.g. 6.77 for $6.77/share

# --- Distractor / noise tables that are NOT required ---
share_repurchases
    id                  INTEGER PRIMARY KEY
    company_id          INTEGER NOT NULL
    fiscal_year         INTEGER NOT NULL
    shares_million      REAL    NOT NULL
    amount_billion_usd  REAL    NOT NULL

stock_split_history
    id                  INTEGER PRIMARY KEY
    company_id          INTEGER NOT NULL
    effective_date      TEXT    NOT NULL  -- ISO date string
    split_ratio         TEXT    NOT NULL  -- e.g. "3:1"

The two pieces of information required for the QA task (total dividends
and dividend-per-share for ACME, 2016) are now stored in two distinct
tables.  An agent must retrieve both values (possibly via separate tools
in the next steps) and perform the necessary arithmetic to obtain the
final answer.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Base companies table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            id      INTEGER PRIMARY KEY,
            name    TEXT UNIQUE NOT NULL
        );
        """
    )

    # Core tables that actually matter
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dividend_totals (
            id                 INTEGER PRIMARY KEY,
            company_id         INTEGER NOT NULL,
            fiscal_year        INTEGER NOT NULL,
            amount_billion_usd REAL    NOT NULL,
            UNIQUE(company_id, fiscal_year),
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS per_share_dividends (
            id                 INTEGER PRIMARY KEY,
            company_id         INTEGER NOT NULL,
            fiscal_year        INTEGER NOT NULL,
            cash_dividend_usd  REAL    NOT NULL,
            UNIQUE(company_id, fiscal_year),
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        """
    )

    # Distractor / noise tables
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS share_repurchases (
            id                 INTEGER PRIMARY KEY,
            company_id         INTEGER NOT NULL,
            fiscal_year        INTEGER NOT NULL,
            shares_million     REAL    NOT NULL,
            amount_billion_usd REAL    NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS stock_split_history (
            id            INTEGER PRIMARY KEY,
            company_id    INTEGER NOT NULL,
            effective_date TEXT NOT NULL,
            split_ratio   TEXT NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert companies
    companies = [
        (1, "ACME"),
        (2, "Globex"),
        (3, "Initech"),
    ]
    cur.executemany("INSERT OR IGNORE INTO companies (id, name) VALUES (?, ?);", companies)

    # Core data – dividend totals (USD billions)
    dividend_totals_rows = [
        # ACME
        (1, 1, 2014, 1.8),
        (2, 1, 2015, 1.9),
        (3, 1, 2016, 2.0),  # <- crucial row for the task
        # Globex – distractors
        (4, 2, 2015, 3.2),
        (5, 2, 2016, 4.1),
        (6, 2, 2017, 4.5),
        # Initech – distractor
        (7, 3, 2016, 0.8),
    ]
    cur.executemany(
        """
        INSERT OR REPLACE INTO dividend_totals (id, company_id, fiscal_year, amount_billion_usd)
        VALUES (?, ?, ?, ?);
        """,
        dividend_totals_rows,
    )

    # Core data – dividends per share (USD per share)
    per_share_rows = [
        # ACME
        (1, 1, 2014, 5.49),
        (2, 1, 2015, 6.15),
        (3, 1, 2016, 6.77),  # <- crucial row for the task
        # Globex – distractors
        (4, 2, 2015, 1.60),
        (5, 2, 2016, 2.05),
        (6, 2, 2017, 2.25),
        # Initech – distractor
        (7, 3, 2016, 0.85),
    ]
    cur.executemany(
        """
        INSERT OR REPLACE INTO per_share_dividends (id, company_id, fiscal_year, cash_dividend_usd)
        VALUES (?, ?, ?, ?);
        """,
        per_share_rows,
    )

    # Populate noise tables ---------------------------------------------------
    share_repurchases_rows = [
        (1, 1, 2016, 8.9, 2.1),
        (2, 1, 2015, 15.2, 3.1),
        (3, 2, 2016, 12.0, 1.4),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO share_repurchases (id, company_id, fiscal_year, shares_million, amount_billion_usd) VALUES (?, ?, ?, ?, ?);",
        share_repurchases_rows,
    )

    stock_split_rows = [
        (1, 1, "2012-05-14", "2:1"),
        (2, 2, "2011-03-22", "3:1"),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO stock_split_history (id, company_id, effective_date, split_ratio) VALUES (?, ?, ?, ?);",
        stock_split_rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure idempotency: delete existing DB if present
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
