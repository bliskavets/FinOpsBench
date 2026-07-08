import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic Database Generator
# -----------------------------------------------------------------------------
# This script builds a minimal SQLite database that contains all information
# required to answer the sample question.  It is the single source of truth for
# the tranche data and the total amount of securitization bonds issued by
# Entergy Gulf States Reconstruction Funding I, LLC.
# -----------------------------------------------------------------------------

BONDS_DATA = [
    # tranche_name, interest_rate (%), due_year, amount_thousand USD
    ("tranche a-1", 5.51, 2013, 93500),
    ("tranche a-2", 5.79, 2018, 121600),
    ("tranche a-3", 5.93, 2022, 114400),
]

TOTAL_DATA = [
    # bond_type, total_amount_thousand USD
    ("senior secured transition bonds", 329500),
]


def create_schema(conn: sqlite3.Connection):
    """Create tables needed for the synthetic financial scenario."""
    cur = conn.cursor()

    # Individual tranches for the securitization bonds
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS transition_bonds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tranche_name TEXT NOT NULL,
            interest_rate REAL NOT NULL,
            due_year INTEGER NOT NULL,
            amount_thousand INTEGER NOT NULL
        );
        """
    )

    # Table to hold totals for different bond groupings
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS bond_totals (
            bond_type TEXT PRIMARY KEY,
            total_amount_thousand INTEGER NOT NULL
        );
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the tranche-level and total-level data into the database."""
    cur = conn.cursor()

    # Insert tranche rows
    cur.executemany(
        """
        INSERT INTO transition_bonds (tranche_name, interest_rate, due_year, amount_thousand)
        VALUES (?, ?, ?, ?);
        """,
        BONDS_DATA,
    )

    # Insert totals rows
    cur.executemany(
        """
        INSERT INTO bond_totals (bond_type, total_amount_thousand)
        VALUES (?, ?)
        ON CONFLICT(bond_type) DO UPDATE SET total_amount_thousand=excluded.total_amount_thousand;
        """,
        TOTAL_DATA,
    )

    conn.commit()


def build_database(output_path: Path):
    """Create the SQLite database and populate it with synthetic data."""
    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite database for the Entergy securitization bond scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to create the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    output_path = Path(args.output)
    build_database(output_path)
