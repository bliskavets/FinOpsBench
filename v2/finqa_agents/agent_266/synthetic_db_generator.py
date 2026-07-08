import argparse
import sqlite3

"""
This script creates a **minimal** synthetic SQLite database that contains all data
necessary to answer the question:
    "What were total mainline operating expenses in 2013?"

Schema (very small on purpose):
------------------------------------------------------
fuel_stats  (
    year TEXT PRIMARY KEY,      -- we keep the annotation "2013 (a)" exactly as in the text
    gallons INTEGER,            -- in millions (to mimic scenario)
    avg_price REAL,             -- average price per gallon (USD)
    fuel_expense INTEGER,       -- aircraft fuel expense (USD millions)
    pct_of_total REAL           -- percentage of total mainline operating expenses (e.g. 35.4 for 35.4%)
)

Only three rows (2012-2014) are required for the computation.  By keeping the
"( a )" annotation in the year column we reproduce the little irregularity that
an agent will have to cope with when searching for the 2013 row via SQL
(`LIKE '2013%'`).
"""

def build_database(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fuel_stats (
            year TEXT PRIMARY KEY,
            gallons INTEGER,
            avg_price REAL,
            fuel_expense INTEGER,
            pct_of_total REAL
        );
        """
    )

    # Insert rows exactly matching the scenario fragment
    rows = [
        ("2014", 3644, 2.91, 10592, 33.2),
        ("2013 ( a )", 3608, 3.08, 11109, 35.4),
        ("2012 ( a )", 3512, 3.19, 11194, 35.8),
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO fuel_stats (year, gallons, avg_price, fuel_expense, pct_of_total) VALUES (?, ?, ?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite DB")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
