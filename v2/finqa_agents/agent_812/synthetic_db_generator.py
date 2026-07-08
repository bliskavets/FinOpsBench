import argparse
import sqlite3
from pathlib import Path

"""
This script generates the minimal synthetic SQLite database that is needed to
answer the sample question.

Schema overview:

1. redemptions
   ---------------------------------------------------------
   id INTEGER PRIMARY KEY AUTOINCREMENT
   fund_type TEXT           -- e.g. "hedge"
   year_end  INTEGER        -- four-digit year of the reporting period end
   amount_billion REAL      -- redeemed amount in **billions** USD

2. hedge_fund_holdings
   ---------------------------------------------------------
   id INTEGER PRIMARY KEY AUTOINCREMENT
   year_end INTEGER         -- four-digit year of the reporting period end
   fair_value_million REAL  -- fair value in **millions** USD

Only the rows necessary for the question are inserted.  More complexity will
be added in the augmented generator.
"""

def create_connection(db_path: str) -> sqlite3.Connection:
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS redemptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fund_type TEXT NOT NULL,
            year_end INTEGER NOT NULL,
            amount_billion REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS hedge_fund_holdings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_end INTEGER NOT NULL,
            fair_value_million REAL NOT NULL
        );
        """
    )

    conn.commit()


def populate_minimal_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Data derived from the scenario description / table
    # 1. Redemption of hedge fund interests during 2012
    cur.execute(
        """
        INSERT INTO redemptions (fund_type, year_end, amount_billion)
        VALUES (?, ?, ?);
        """,
        (
            "hedge",  # fund_type
            2012,      # year_end (December 2012 period)
            1.06       # amount in billions USD
        ),
    )

    # 2. Fair value of remaining hedge fund investments as of 12/31/2012
    cur.execute(
        """
        INSERT INTO hedge_fund_holdings (year_end, fair_value_million)
        VALUES (?, ?);
        """,
        (
            2012,
            2167.0,  # amount in millions USD
        ),
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    init_schema(conn)
    populate_minimal_data(conn)
    conn.close()


if __name__ == "__main__":
    main()
