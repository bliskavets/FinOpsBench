import argparse
import os
import sqlite3
from pathlib import Path
from typing import List, Tuple

###############################################################################
# Synthetic *augmented* finance DB generator                                  #
#                                                                             #
# The goal of this version is to build a more complex schema than the minimal #
# one used in the basic environment so that agents need to traverse multiple  #
# tables (and occasionally ignore distracting records) to reach the relevant  #
# information.  Irrelevant bonds / metrics are inserted on purpose.            #
###############################################################################


def create_connection(db_file: str) -> sqlite3.Connection:
    """Create / open a SQLite connection."""
    return sqlite3.connect(db_file)


# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def initialise_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop any leftover tables from a previous run so the generator is idempotent.
    cur.executescript(
        """
        DROP TABLE IF EXISTS bond_financials;
        DROP TABLE IF EXISTS bonds;
        DROP TABLE IF EXISTS locations;
        """
    )

    # Normalised schema ------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE locations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            state TEXT NOT NULL,
            county TEXT NOT NULL,
            facility_type TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE bonds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location_id INTEGER NOT NULL,
            bond_name TEXT NOT NULL,
            bond_term_years INTEGER NOT NULL,
            issue_year INTEGER,        -- optional/detail noise
            FOREIGN KEY(location_id) REFERENCES locations(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE bond_financials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bond_id INTEGER NOT NULL,
            metric TEXT NOT NULL,              -- e.g. 'authorized', 'drawn', 'yield', ...
            amount_million REAL NOT NULL,
            currency TEXT NOT NULL DEFAULT 'USD',
            FOREIGN KEY(bond_id) REFERENCES bonds(id)
        )
        """
    )

    # Helpful index to speed up metric look-ups.
    cur.execute("CREATE INDEX idx_financials_bond_metric ON bond_financials(bond_id, metric)")

    conn.commit()


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def insert_locations(cur: sqlite3.Cursor) -> List[int]:
    """Insert location records and return their generated IDs in order."""
    locations_data = [
        ("franklin kentucky distribution center", "Kentucky", "Simpson", "distribution center"),
        ("macon georgia distribution center", "Georgia", "Bibb", "distribution center"),
        ("brentwood tennessee store support center", "Tennessee", "Williamson", "store support center"),
        # Noise / distractor locations
        ("phoenix arizona fulfilment hub", "Arizona", "Maricopa", "fulfilment hub"),
    ]

    cur.executemany(
        "INSERT INTO locations (description, state, county, facility_type) VALUES (?, ?, ?, ?)",
        locations_data,
    )
    return [row[0] for row in cur.execute("SELECT id FROM locations ORDER BY id").fetchall()]


def insert_bonds(cur: sqlite3.Cursor, location_ids: List[int]) -> List[int]:
    """Insert bond master records and return their IDs (order corresponds to meaningful bonds first)."""
    bonds_data = [
        (location_ids[0], "Franklin KY DC Industrial Revenue Bond 2047", 30, 2017),
        (location_ids[1], "Macon GA DC Industrial Revenue Bond 2032", 15, 2017),
        (location_ids[2], "Brentwood TN SSC Industrial Revenue Bond 2027", 10, 2017),
        # A completely unrelated bond that should be ignored for the task
        (location_ids[3], "Phoenix AZ Fulfilment Hub Bond 2040", 25, 2020),
    ]

    cur.executemany(
        "INSERT INTO bonds (location_id, bond_name, bond_term_years, issue_year) VALUES (?, ?, ?, ?)",
        bonds_data,
    )
    return [row[0] for row in cur.execute("SELECT id FROM bonds ORDER BY id").fetchall()]


def insert_bond_financials(cur: sqlite3.Cursor, bond_ids: List[int]):
    """Populate authorised/drawn metrics plus extra noise metrics."""
    financials: List[Tuple[int, str, float]] = [
        # Relevant bonds – figures in millions (USD)
        (bond_ids[0], "authorized", 54.0),
        (bond_ids[0], "drawn", 51.8),
        (bond_ids[1], "authorized", 58.0),
        (bond_ids[1], "drawn", 49.9),
        (bond_ids[2], "authorized", 78.0),
        (bond_ids[2], "drawn", 75.3),

        # Irrelevant bond – still complete
        (bond_ids[3], "authorized", 120.0),
        (bond_ids[3], "drawn", 118.5),

        # Noise metrics for various bonds
        (bond_ids[0], "yield", 3.2),
        (bond_ids[1], "yield", 3.5),
        (bond_ids[2], "yield", 3.1),
        (bond_ids[3], "yield", 4.0),
    ]

    cur.executemany(
        "INSERT INTO bond_financials (bond_id, metric, amount_million) VALUES (?, ?, ?)",
        financials,
    )


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    location_ids = insert_locations(cur)
    bond_ids = insert_bonds(cur, location_ids)
    insert_bond_financials(cur, bond_ids)
    conn.commit()


def main(db_path: str):
    # Ensure the output directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    # Start fresh each time for reproducibility
    if os.path.exists(db_path):
        os.remove(db_path)

    with create_connection(db_path) as conn:
        initialise_schema(conn)
        populate_data(conn)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()
    main(args.output)
