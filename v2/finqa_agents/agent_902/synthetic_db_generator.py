import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic DB Generator
# -----------------------------------------------------------------------------
# This script builds a minimal SQLite database that models the portion of the
# 10-K "Equity Compensation Plan Information" table needed to answer the target
# question.
# -----------------------------------------------------------------------------

def build_db(db_path: Path) -> None:
    """Create and populate the SQLite database."""
    # Establish connection (will create file if it does not exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # For a clean run in an existing directory, drop the table if it exists
    cur.execute("DROP TABLE IF EXISTS equity_compensation_plans")

    # Create table schema
    cur.execute(
        """
        CREATE TABLE equity_compensation_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_category TEXT NOT NULL,
            shares_to_be_issued INTEGER NOT NULL,   -- Column (a)
            weighted_avg_exercise_price REAL,       -- Column (b)
            securities_remaining INTEGER NOT NULL   -- Column (c)
        )
        """
    )

    # ------------------------------------------------------------------
    # Insert rows mirroring the values provided in the Scenario excerpt
    # ------------------------------------------------------------------
    rows = [
        (
            "equity compensation plans approved by security holders",
            34_317_386,   # shares_to_be_issued
            16.11,        # weighted-average exercise price
            52_359_299    # securities_remaining
        ),
        (
            "equity compensation plans not approved by security holders",
            612_500,
            27.53,
            2_014
        ),
        (
            "total",
            34_929_886,
            16.31,
            52_359_299  # as reported in the filing
        )
    ]

    cur.executemany(
        """
        INSERT INTO equity_compensation_plans (
            plan_category,
            shares_to_be_issued,
            weighted_avg_exercise_price,
            securities_remaining
        ) VALUES (?, ?, ?, ?)
        """,
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
