import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic DB generator (simple version)
# -----------------------------------------------------------------------------
# This script creates a lightweight SQLite database that contains just enough
# structured information for an agent (or a deterministic "plan" script) to
# compute the answer to the question:
#     "What percent of the increase in net cash from operations between 2016
#      and 2017 was due to working-capital changes?"
#
# Schema overview (v1):
#   1. operating_cash_flows
#        year INTEGER PRIMARY KEY
#        net_cash_operating REAL   -- dollar amount in millions
#
#   2. working_capital_changes
#        year INTEGER              -- fiscal year with the WC impact
#        contribution REAL         -- amount of cash-flow change attributable to WC (millions)
#
# The answer can be obtained in two hops:
#   a) look up net_cash_operating for 2016 and 2017, compute the increase
#   b) look up the working-capital contribution for 2017
#   c) compute percentage  = contribution / increase * 100
# -----------------------------------------------------------------------------

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Operating cash flows table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS operating_cash_flows (
            year INTEGER PRIMARY KEY,
            net_cash_operating REAL
        )
        """
    )

    # Working-capital contribution table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS working_capital_changes (
            year INTEGER,
            contribution REAL,
            PRIMARY KEY (year)
        )
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert net cash provided by operating activities (in millions)
    cash_data = [
        (2016, 1688.4),
        (2017, 1900.5),
        (2018, 2420.9),  # not strictly needed but adds realism
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO operating_cash_flows (year, net_cash_operating) VALUES (?, ?)",
        cash_data,
    )

    # Insert working-capital contribution for FY17 vs FY16
    wc_data = [
        (2017, 111.6),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO working_capital_changes (year, contribution) VALUES (?, ?)",
        wc_data,
    )
    conn.commit()


def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    try:
        create_tables(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved.",
    )
    args = parser.parse_args()
    db_path = Path(args.output)
    build_database(db_path)
    print(f"Synthetic database created at {db_path}")


if __name__ == "__main__":
    main()
