import argparse
import sqlite3
import os

"""
This script generates a *minimal* synthetic SQLite database that contains
just enough information to answer the question:

    "What was the difference in percentage 5-year cumulative total return for
    Comcast Class A stock and the S&P 500 stock index for the year ended 2015?"

The database is intentionally small at this stage (step 2).  In later steps we
will augment it with additional tables and data to create a more challenging
environment for the agent.  For now we keep the schema simple so the baseline
solution is easy to verify.
"""

def build_database(path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop the table if it already exists (so the script is idempotent)
    cur.execute("DROP TABLE IF EXISTS cumulative_returns")

    # Simple table holding the yearly cumulative total return amounts (indexed to $100 in 2010)
    cur.execute(
        """
        CREATE TABLE cumulative_returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            index_name TEXT NOT NULL,
            year INTEGER NOT NULL,
            cumulative_total_return REAL NOT NULL
        )
        """
    )

    # Data extracted from the scenario table
    data_rows = [
        ("Comcast Class A", 2011, 110),
        ("Comcast Class A", 2012, 177),
        ("Comcast Class A", 2013, 250),
        ("Comcast Class A", 2014, 282),
        ("Comcast Class A", 2015, 279),
        ("S&P 500 Stock Index", 2011, 102),
        ("S&P 500 Stock Index", 2012, 118),
        ("S&P 500 Stock Index", 2013, 156),
        ("S&P 500 Stock Index", 2014, 177),
        ("S&P 500 Stock Index", 2015, 180),
    ]

    cur.executemany(
        "INSERT INTO cumulative_returns (index_name, year, cumulative_total_return) VALUES (?,?,?)",
        data_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
