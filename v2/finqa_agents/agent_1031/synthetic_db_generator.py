import argparse
import sqlite3
import os

"""
This script generates a minimal synthetic SQLite database that contains
all figures necessary to compute the share of the 2004 net-revenue change
that is attributable to the volume/weather driver.
The schema purposefully mirrors the logical structure found in the
financial discussion:

1. net_revenue_summary  – total net revenue by year
2. net_revenue_drivers  – individual drivers of year-over-year change
"""


def build_db(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Drop tables if they already exist (for idempotency when re-running)
    cur.execute("DROP TABLE IF EXISTS net_revenue_summary;")
    cur.execute("DROP TABLE IF EXISTS net_revenue_drivers;")

    # Create tables
    cur.execute(
        """
        CREATE TABLE net_revenue_summary (
            year INTEGER PRIMARY KEY,
            net_revenue REAL          -- values are in millions of dollars
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE net_revenue_drivers (
            year        INTEGER,      -- the year whose change these drivers explain
            driver_name TEXT,
            amount      REAL,         -- in millions of dollars
            PRIMARY KEY (year, driver_name)
        );
        """
    )

    # Populate tables with only the data needed for the task
    # Net revenue amounts (in millions)
    cur.executemany(
        "INSERT INTO net_revenue_summary(year, net_revenue) VALUES(?, ?);",
        [
            (2003, 208.3),
            (2004, 239.0),
        ],
    )

    # Drivers that explain the *change* from 2003 → 2004
    cur.executemany(
        "INSERT INTO net_revenue_drivers(year, driver_name, amount) VALUES(?, ?, ?);",
        [
            (2004, "base_rates", 10.6),
            (2004, "volume_weather", 8.3),
            (2004, "deferrals_2004", 7.5),
            (2004, "price_unbilled", 3.7),
            (2004, "other", 0.6),
        ],
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to store the generated SQLite database.",
    )
    args = parser.parse_args()

    # Remove any pre-existing DB at the same path so the script is idempotent.
    if os.path.exists(args.output):
        os.remove(args.output)

    with sqlite3.connect(args.output) as conn:
        build_db(conn)

    print(f"Synthetic database created at: {args.output}")


if __name__ == "__main__":
    main()