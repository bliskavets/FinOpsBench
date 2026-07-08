import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic Finance DB Generator
# ---------------------------------------------------------------------------
# This script creates a small SQLite database that captures the portion of the
# Black-Scholes option-pricing table that is necessary to answer the question
# "What was the lowest intrinsic value per share for the calculation in the
# table?".  
#
# The schema is intentionally simple at this stage – it is sufficient to store
# yearly metrics that appear in the disclosure (intrinsic value, exercise
# proceeds, income tax benefit realised).  In later stages an augmented version
# of this generator will enlarge and complicate the schema.
# ---------------------------------------------------------------------------


def build_schema(conn: sqlite3.Connection):
    """Create the schema needed for the synthetic environment."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS option_metrics (
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )
    conn.commit()


def insert_initial_data(conn: sqlite3.Connection):
    """Insert the three years of data from the scenario."""
    data = [
        # year,            metric,                  value
        (2018, "intrinsic value",            9.0),
        (2017, "intrinsic value",           10.0),
        (2016, "intrinsic value",           18.0),
        (2018, "exercise proceeds",          7.0),
        (2017, "exercise proceeds",         11.0),
        (2016, "exercise proceeds",         15.0),
        (2018, "income tax benefit realized", 2.0),
        (2017, "income tax benefit realized", 3.0),
        (2016, "income tax benefit realized", 6.0),
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO option_metrics (year, metric, value)
        VALUES (?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        build_schema(conn)
        insert_initial_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for option metrics")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the sqlite database to create")
    args = parser.parse_args()

    main(Path(args.output))
