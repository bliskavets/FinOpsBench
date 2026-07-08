import argparse
import sqlite3

"""
This generator builds the **minimal** SQLite schema necessary for the task:
1. earnings_per_share  – diluted EPS figures for each year.
2. share_counts        – weighted-average diluted share counts (in millions) for each year.
The correct plan (later) will multiply the 2008 diluted EPS by the 2008 diluted share count
to obtain the 2008 net income (in millions).
"""

def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Remove any existing tables (makes the script idempotent)
    cur.execute("DROP TABLE IF EXISTS earnings_per_share")
    cur.execute("DROP TABLE IF EXISTS share_counts")

    # Create tables
    cur.execute(
        """
        CREATE TABLE earnings_per_share (
            year INTEGER PRIMARY KEY,
            basic REAL,
            diluted REAL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE share_counts (
            year INTEGER PRIMARY KEY,
            diluted_shares_mil REAL  -- in millions
        )
        """
    )

    # Populate tables with the figures extracted from the scenario
    eps_rows = [
        (2006, 8.89, 8.69),
        (2007, 9.32, 9.24),
        (2008, -8.99, -8.99),  # losses reported as negatives in scenario
    ]

    shares_rows = [
        (2006, 315.9),
        (2007, 319.1),
        (2008, 306.7),
    ]

    cur.executemany(
        "INSERT INTO earnings_per_share(year, basic, diluted) VALUES (?,?,?)",
        eps_rows,
    )
    cur.executemany(
        "INSERT INTO share_counts(year, diluted_shares_mil) VALUES (?,?)",
        shares_rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite DB")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        build_schema(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
