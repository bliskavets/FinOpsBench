import argparse
import sqlite3
from pathlib import Path

"""
This script creates a very small SQLite database that mirrors the pieces of
information needed to answer the question:
    "what percent of the total common stock is under the vertex 401 ( k ) plan?"

The database contains a single table –  plan_stocks  – with a row per stock
reservation plan and the number of shares (in thousands) reserved under that
plan.  Only the rows required to compute the correct answer are inserted.

Table: plan_stocks
-----------------------------------------------------------
plan_id      INTEGER  PRIMARY KEY AUTOINCREMENT
plan_name    TEXT     UNIQUE NOT NULL
shares_kt    INTEGER  NOT NULL   (shares in thousands)
-----------------------------------------------------------

Data inserted (shares are in thousands, exactly as in the scenario table):
  1. "common stock under stock and option plans"  -> 17739
  2. "common stock under the vertex purchase plan" -> 842
  3. "common stock under the vertex 401 ( k ) plan" -> 270

With these rows an agent (or the reference solution) can: 1) retrieve the
shares for the 401(k) plan, 2) compute the total (SUM over all rows), and 3)
calculate the desired percentage.
"""

def create_db(db_path: Path):
    """Create the SQLite database and populate it with synthetic data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Start fresh if table already exists
    cur.execute("DROP TABLE IF EXISTS plan_stocks;")

    cur.execute(
        """
        CREATE TABLE plan_stocks (
            plan_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_name   TEXT UNIQUE NOT NULL,
            shares_kt   INTEGER NOT NULL  -- shares in thousands
        );
        """
    )

    # Insert the three relevant rows
    rows = [
        ("common stock under stock and option plans", 17739),
        ("common stock under the vertex purchase plan", 842),
        ("common stock under the vertex 401 ( k ) plan", 270),
    ]

    cur.executemany(
        "INSERT INTO plan_stocks (plan_name, shares_kt) VALUES (?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite database for the finance scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be stored.",
    )

    args = parser.parse_args()
    db_path = Path(args.output)
    create_db(db_path)


if __name__ == "__main__":
    main()
