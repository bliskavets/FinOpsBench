import argparse
import sqlite3

# ------------------------------
# Synthetic DB generator (basic)
# ------------------------------
# This script creates the minimal database that contains the data
# required to compute the increase in gross-margin percentage 
# between 2012 and 2011.
#
# One table is enough for the initial version:
#   financial_metrics(year INTEGER PRIMARY KEY,
#                     gross_margin_percentage REAL)
# -------------------------------------------------------------

def create_schema_and_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Schema
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            year INTEGER PRIMARY KEY,
            gross_margin_percentage REAL
        )
        """
    )

    # Minimal rows necessary for the task
    rows = [
        (2010, 39.4),
        (2011, 40.5),
        (2012, 43.9),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO financial_metrics(year, gross_margin_percentage) VALUES (?, ?)",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be saved")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema_and_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()