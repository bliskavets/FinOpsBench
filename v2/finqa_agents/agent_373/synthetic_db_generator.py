import argparse
import sqlite3
from pathlib import Path

# Synthetic database generator for the initial (non-augmented) environment.
# It creates a single table that stores cumulative total return values for
# different market entities across several dates.
# Only the data that is strictly necessary to answer the target question is
# inserted, but the schema is generic enough for future extension.

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity TEXT NOT NULL,
            date TEXT NOT NULL,
            cumulative_return REAL NOT NULL,
            UNIQUE(entity, date)
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert the minimum set of rows needed to answer the question."""

    data = [
        # United Parcel Service Inc. (UPS)
        ("united parcel service inc .", "12/31/2009", 100.00),
        ("united parcel service inc .", "12/31/2010", 130.29),
        ("united parcel service inc .", "12/31/2011", 135.35),
        ("united parcel service inc .", "12/31/2012", 140.54),
        ("united parcel service inc .", "12/31/2013", 205.95),
        ("united parcel service inc .", "12/31/2014", 223.79),

        # Standard & Poor's 500 Index (S&P 500)
        ("standard & poor 2019s 500 index", "12/31/2009", 100.00),
        ("standard & poor 2019s 500 index", "12/31/2010", 115.06),
        ("standard & poor 2019s 500 index", "12/31/2011", 117.48),
        ("standard & poor 2019s 500 index", "12/31/2012", 136.26),
        ("standard & poor 2019s 500 index", "12/31/2013", 180.38),
        ("standard & poor 2019s 500 index", "12/31/2014", 205.05),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO returns (entity, date, cumulative_return) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    output_path = Path(args.output)
    if output_path.exists():
        output_path.unlink()  # Remove existing DB to start fresh

    conn = sqlite3.connect(str(output_path))

    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()

    print(f"Synthetic database created at {output_path.resolve()}")


if __name__ == "__main__":
    main()
