import argparse
import os
import sqlite3


def create_fleet_stats_table(conn: sqlite3.Connection):
    """Create the fleet_stats table inside the provided SQLite connection."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS fleet_stats (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            line_of_business  TEXT    NOT NULL UNIQUE,
            num_vehicles      INTEGER NOT NULL,
            avg_age           REAL
        );
        """
    )
    conn.commit()


def populate_fleet_stats(conn: sqlite3.Connection):
    """Insert the synthetic rows needed to answer the question."""
    rows = [
        ("residential",                 7200, 7.0),
        ("small-container commercial",  4400, 7.0),
        ("large-container industrial",  4000, 9.0),
        ("total",                      15600, 7.5),
    ]
    conn.executemany(
        """
        INSERT OR REPLACE INTO fleet_stats (line_of_business, num_vehicles, avg_age)
        VALUES (?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for fleet statistics.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Remove the file if it already exists to ensure a fresh DB each run
    if os.path.exists(args.output):
        os.remove(args.output)

    # Create and populate the database
    conn = sqlite3.connect(args.output)
    try:
        create_fleet_stats_table(conn)
        populate_fleet_stats(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
