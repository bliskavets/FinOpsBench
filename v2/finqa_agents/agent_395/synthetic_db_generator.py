import argparse
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic Database Generator
# -----------------------------------------------------------------------------
# This script builds a lightweight SQLite database that contains just enough
# structured information to compute the requested value: the percentage of
# intersegment sales relative to total sales for a given year.
# -----------------------------------------------------------------------------


def build_db(path: str):
    """Create the SQLite database with the minimal schema and seed data."""

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop the table if it already exists so the script is idempotent.
    cur.execute("DROP TABLE IF EXISTS financial_metrics;")

    # Simple wide table: one row per (year, metric_name).
    cur.execute(
        """
        CREATE TABLE financial_metrics (
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )

    # ------------------------------------------------------------------
    # Seed data – sourced from the scenario's markdown table
    # Values are stored as pure numbers (no currency symbols).
    # ------------------------------------------------------------------
    data_rows = [
        # year, metric, value
        (2013, "intersegment_sales", 178.0),
        (2013, "total_sales", 7284.0),
        (2013, "third_party_sales", 7106.0),

        (2014, "intersegment_sales", 185.0),
        (2014, "total_sales", 7536.0),
        (2014, "third_party_sales", 7351.0),

        (2015, "intersegment_sales", 125.0),
        (2015, "total_sales", 6363.0),
        (2015, "third_party_sales", 6238.0),
    ]

    cur.executemany(
        "INSERT INTO financial_metrics (year, metric, value) VALUES (?, ?, ?);",
        data_rows,
    )

    conn.commit()
    conn.close()


def cli():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    cli()
