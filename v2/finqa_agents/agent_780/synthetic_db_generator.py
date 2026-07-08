import sqlite3
import argparse
import os

"""
synthetic_db_generator.py
------------------------
Creates a minimal SQLite database that contains just enough data to answer the
question:
    "What is the increase observed in the interest net of capitalized interest
     during 2015 and 2016?"

Schema (v1):
    financial_metrics
        id           INTEGER PRIMARY KEY AUTOINCREMENT
        year         INTEGER NOT NULL
        metric_name  TEXT    NOT NULL
        value        INTEGER NOT NULL  -- stored in original currency units

Only three rows are needed for the metric "interest net of capitalized
interest" for the years 2014-2016.  Additional metrics will be added later in
synthetic_db_generator_augmented.py.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop if exists for idempotency
    cur.execute("DROP TABLE IF EXISTS financial_metrics")
    cur.execute(
        """
        CREATE TABLE financial_metrics (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            metric_name TEXT    NOT NULL,
            value       INTEGER NOT NULL
        )
        """
    )
    conn.commit()


def populate_base_data(conn: sqlite3.Connection):
    """Insert minimal data required to compute the answer."""
    data = [
        # (year, metric_name, value)
        (2014, "interest net of capitalized interest", 197383),
        (2015, "interest net of capitalized interest", 222088),
        (2016, "interest net of capitalized interest", 252030),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO financial_metrics (year, metric_name, value) VALUES (?, ?, ?)",
        data,
    )
    conn.commit()


def build_database(path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    conn = sqlite3.connect(path)
    try:
        create_schema(conn)
        populate_base_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for agent environment")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic finance database created at {args.output}")


if __name__ == "__main__":
    main()
