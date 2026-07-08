import argparse
import sqlite3
import os

"""
synthetic_db_generator.py

Creates a local SQLite database that contains the minimal schema and data
necessary to answer the question:
    "what is the par value of the redeemed preferred a units , in millions?"

For the simple (non-augmented) environment we only need a single table that
records the redemption information for each class of units.  The table is
populated with the same data that appeared in the original scenario.

The database file is written to the path supplied in the --output argument
(default: synthetic_finance.db).
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Data taken from the scenario.  In a real-world setting this would be loaded
# from raw source documents, but for the purposes of the synthetic environment
# we embed the rows directly so that the generator is completely deterministic.
# ---------------------------------------------------------------------------
REDEEMED_UNITS_ROWS = [
    # (unit_type, units_redeemed, par_value_millions, redemption_type)
    ("preferred a units",       2_200_000, 4.8,  "cash"),
    ("class a preferred units",        2000, 20.0, "cash"),
    ("class b-1 preferred units",      2438, 24.4, "cash"),
    ("class b-2 preferred units",      5576, 55.8, "cash/charitable contribution"),
    ("class c downreit units",        61804, 1.9,  "cash"),
]


def create_schema(conn: sqlite3.Connection):
    """Create the tables required for the basic environment."""
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS redeemed_units (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_type         TEXT NOT NULL,
            units_redeemed    INTEGER NOT NULL,
            par_value_millions REAL NOT NULL,
            redemption_type   TEXT NOT NULL
        );
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the hard-coded redemption rows into the database."""
    cur = conn.cursor()

    cur.executemany(
        """
        INSERT INTO redeemed_units (
            unit_type, units_redeemed, par_value_millions, redemption_type
        ) VALUES (?,?,?,?);
        """,
        REDEEMED_UNITS_ROWS,
    )

    conn.commit()


def build_database(db_path: str):
    """Create a fresh SQLite database file at `db_path`."""
    # Remove a pre-existing file so that repeated runs are idempotent.
    if os.path.exists(db_path):
        os.remove(db_path)

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_data(conn)


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate the synthetic finance database")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path where the SQLite database will be saved")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic finance database created at: {args.output}")


if __name__ == "__main__":
    main()
