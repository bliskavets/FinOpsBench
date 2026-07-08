import argparse
import sqlite3

"""
Synthetic Database Generator (base version)

This script creates a very small SQLite database that contains exactly the
information required to calculate the percentage change in the weighted
average common shares outstanding for basic computations between 2015 and 2016.

Schema
------
shares_statistics
    year INTEGER
    metric TEXT            -- e.g., 'basic', 'diluted', etc.
    value REAL             -- numeric value of the metric for the given year

Only the rows actually needed for the task are stored, but we also insert a
few extra rows (different metrics for the same years) so that the agent must
select the correct ones via the tools that will be provided.
"""

def create_schema(con: sqlite3.Connection):
    cur = con.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS shares_statistics (
            year   INTEGER NOT NULL,
            metric TEXT    NOT NULL,
            value  REAL    NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )
    con.commit()


def populate_data(con: sqlite3.Connection):
    rows = [
        # Basic weighted-average common shares outstanding (in millions)
        (2016, "basic",   299.3),
        (2015, "basic",   310.3),
        (2014, "basic",   316.8),

        # Additional, potentially distracting metrics
        (2016, "dilutive_effect_awards", 3.8),
        (2015, "dilutive_effect_awards", 4.4),
        (2014, "dilutive_effect_awards", 5.6),

        (2016, "diluted", 303.1),
        (2015, "diluted", 314.7),
        (2014, "diluted", 322.4),
    ]
    cur = con.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO shares_statistics (year, metric, value) VALUES (?, ?, ?);",
        rows,
    )
    con.commit()


def main(db_path: str):
    con = sqlite3.connect(db_path)
    try:
        create_schema(con)
        populate_data(con)
    finally:
        con.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for finance QA task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    main(args.output)
