import argparse
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Synthetic DB Generator for the Visa IPO proceeds scenario
# -----------------------------------------------------------------------------
# The question we want agents to eventually answer is:
# "What portion of the IPO net proceeds was used for funding the escrow account?"
# To make this computable, we store the overall net proceeds and every individual
# usage of those proceeds in an SQLite database.  We purposefully keep some extra
# rows that are *not* needed for the final answer so that the environment is not
# trivially solvable by inspecting the first two rows.
# -----------------------------------------------------------------------------


def create_schema(conn: sqlite3.Connection):
    """Create the database schema."""
    c = conn.cursor()
    # A single table is enough for step-2.  We will complicate things later in the
    # augmented generator.
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS ipo_proceeds_usage (
            id              INTEGER PRIMARY KEY,
            description     TEXT NOT NULL,
            amount_billions REAL NOT NULL,   -- positive for inflow, negative for outflow
            event_date      TEXT             -- optional informational column
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Populate the table with the figures that appear in the scenario."""
    rows = [
        (1, "Net IPO proceeds", 19.1, "2008-03-19"),
        (2, "March 2008 redemptions of Class B & Class C (Series I) common stock", -13.4, "2008-03-31"),
        (3, "Funding of escrow account", -3.0, "2008-03-31"),
        (4, "Balance at September 30 2008", 2.7, "2008-09-30"),
        (5, "October 2008 redemptions of Class C (Series II & III) common stock", -2.7, "2008-10-31"),
        (6, "Balance of proceeds following October redemptions", 0.0, "2008-10-31"),
    ]
    conn.executemany(
        "INSERT INTO ipo_proceeds_usage (id, description, amount_billions, event_date) VALUES (?, ?, ?, ?)",
        rows,
    )
    conn.commit()


def main(db_path: str):
    # Ensure the parent directory exists
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite DB modelling Visa IPO proceeds usage"
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    main(args.output)
