import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic Database Generator for the Finance Scenario
# -----------------------------------------------------------------------------
# This script creates a tiny SQLite database that contains only the information
# needed to answer the question:
#   "What is the change in percentage points in debt-to-capital ratio from 2008
#    to 2009?"
#
# A single table, capital_ratios, is created with the following columns:
#   metric   TEXT    – name of the financial metric (e.g., "debt_to_capital")
#   year     INTEGER – fiscal year
#   value    REAL    – the value of the metric (percentage, stored as float)
# -----------------------------------------------------------------------------

def build_database(db_path: Path):
    """Create the SQLite database and populate it with synthetic data."""

    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Drop the table if it already exists to guarantee idempotency
        cur.execute("DROP TABLE IF EXISTS capital_ratios")

        # Create schema
        cur.execute(
            """
            CREATE TABLE capital_ratios (
                metric TEXT NOT NULL,
                year   INTEGER NOT NULL,
                value  REAL NOT NULL,
                PRIMARY KEY(metric, year)
            )
            """
        )

        # Insert the data rows we need.  Values are expressed as simple floats,
        # representing the percentage figures reported in the original table.
        data = [
            ("debt_to_capital", 2007, 57.6),
            ("debt_to_capital", 2008, 59.7),
            ("debt_to_capital", 2009, 57.3),
            # We can optionally insert the other metrics visible in the source
            # table.  They are not required for the current answer, but keeping
            # them makes the DB look a bit more realistic and will be handy for
            # later augmentation.
            ("net_debt_to_net_capital", 2007, 54.7),
            ("net_debt_to_net_capital", 2008, 55.6),
            ("net_debt_to_net_capital", 2009, 53.5),
            ("cash_effect_on_debt", 2007, 2.9),
            ("cash_effect_on_debt", 2008, 4.1),
            ("cash_effect_on_debt", 2009, 3.8),
        ]
        cur.executemany(
            "INSERT INTO capital_ratios (metric, year, value) VALUES (?, ?, ?)",
            data,
        )

        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
