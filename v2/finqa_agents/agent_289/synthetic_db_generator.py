import argparse
import sqlite3
import os

def create_database(db_path: str):
    """Create a synthetic finance database with minimal data needed to answer the question.
    The schema is intentionally simple for the initial version. A single table holds different
    capital metrics for different years.
    """

    # Remove the database if it already exists to guarantee idempotency of the generator.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the core table.
    cur.execute(
        """
        CREATE TABLE capital_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            metric_name TEXT NOT NULL,
            value INTEGER NOT NULL  -- stored in millions USD
        );
        """
    )

    # Insert only the rows strictly required to answer the current question.
    metrics = [
        (2013, 'basel_i_tier1_common_capital', 28484),
        (2013, 'estimated_basel_iii_transitional_tier1_common_capital_with_2014_phase_ins', 28886),
    ]

    cur.executemany(
        "INSERT INTO capital_metrics (year, metric_name, value) VALUES (?, ?, ?);",
        metrics,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()