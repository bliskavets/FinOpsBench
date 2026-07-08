import argparse
import sqlite3

# Synthetic database generator for the finance scenario
# Creates a single table that is sufficient to answer:
#   "What was the average net pension cost from 2017 to 2019 (in millions)?"
#
# The table stores the net pension cost (in millions of dollars) for each year.


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema needed for the scenario."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS pension_costs (
            year INTEGER PRIMARY KEY,
            net_pension_cost REAL  -- value in millions of dollars
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic rows needed to answer the question."""
    cur = conn.cursor()
    data = [
        (2019, 135.0),
        (2018, 137.0),
        (2017, 138.0),
    ]
    cur.executemany("INSERT OR REPLACE INTO pension_costs(year, net_pension_cost) VALUES (?, ?);", data)
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite DB file")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)

    create_schema(conn)
    populate_data(conn)

    conn.close()


if __name__ == "__main__":
    main()