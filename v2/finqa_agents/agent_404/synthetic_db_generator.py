import argparse
import sqlite3
from pathlib import Path


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema necessary for modelling hedging instruments."""
    cur = conn.cursor()
    # Table stores each hedge instrument and its notional amount (in millions)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS hedging_instruments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            instrument_name TEXT NOT NULL,
            designation_type TEXT NOT NULL,  -- e.g. fair_value, cash_flow, undesignated
            notional_amount_million REAL NOT NULL,
            as_of_date TEXT NOT NULL          -- ISO format date
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    """Insert a small synthetic seed dataset containing the figures mentioned in the scenario
    plus a couple of distractor rows.
    """
    rows = [
        # rows relevant to the final answer
        (
            "Interest rate swap agreements",  # description
            "fair_value",                      # designation_type
            375.0,                              # notional amount in millions
            "2009-10-31",                     # as-of date
        ),
        (
            "Analog Devices Inc. notes",       # second designated hedge
            "cash_flow",                       # designation_type
            128.0,
            "2009-10-31",
        ),
        # distractor / irrelevant rows
        (
            "Undesignated commodity hedge portfolio",
            "undesignated",
            38.0,
            "2009-10-31",
        ),
        (
            "FX forward contracts (designated)",
            "cash_flow",
            50.0,
            "2009-10-31",
        ),
    ]
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO hedging_instruments (
            instrument_name,
            designation_type,
            notional_amount_million,
            as_of_date
        ) VALUES (?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def generate_database(output_path: Path):
    """Generate the SQLite database at the requested location."""
    # Ensure parent directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(output_path))
    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic SQLite DB for the hedging-instrument scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    generate_database(Path(args.output))


if __name__ == "__main__":
    main()
