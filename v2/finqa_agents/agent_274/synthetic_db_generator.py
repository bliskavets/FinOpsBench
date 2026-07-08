import argparse
import sqlite3
from pathlib import Path


def create_cost_schedule_table(conn: sqlite3.Connection):
    """Create the cost_schedule table and populate it with the scenario data."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS cost_schedule (
            period TEXT PRIMARY KEY,
            cost_in_thousands INTEGER NOT NULL
        );
        """
    )

    # Scenario-specific data (all amounts are already in thousands of dollars)
    data = [
        ("2018", 148_716),
        ("2019", 132_547),
        ("2020", 119_639),
        ("2021", 107_400),
        ("2022", 102_884),
        ("thereafter", 857_454),
        # We purposefully do NOT insert the printed total so that any consumer must
        # compute it; this mirrors how a real analyst would work with raw data.
    ]

    conn.executemany(
        "INSERT OR REPLACE INTO cost_schedule (period, cost_in_thousands) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite database for testing agents.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    # Connect (this creates the file if it does not exist)
    conn = sqlite3.connect(args.output)

    try:
        create_cost_schedule_table(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
