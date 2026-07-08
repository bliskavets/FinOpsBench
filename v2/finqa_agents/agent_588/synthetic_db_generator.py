import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic Database Generator
# -----------------------------------------------------------------------------
# This script builds a tiny SQLite database that contains just enough information
# to answer the question about accumulated other comprehensive income (AOCI).
# It purposefully keeps the schema minimal at this stage – complexity will be
# added later in the augmented version.
# -----------------------------------------------------------------------------
# Schema
#   components (id INTEGER PRIMARY KEY, name TEXT UNIQUE)
#   balances   (component_id INTEGER, year INTEGER, balance REAL,
#               FOREIGN KEY(component_id) REFERENCES components(id))
# -----------------------------------------------------------------------------
# We only insert the 2008 balances that are relevant for the calculation.
# -----------------------------------------------------------------------------

def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop tables if they exist (makes the script idempotent)
    cur.execute("DROP TABLE IF EXISTS balances;")
    cur.execute("DROP TABLE IF EXISTS components;")

    # Create tables
    cur.execute(
        """
        CREATE TABLE components (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE balances (
            component_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            balance REAL NOT NULL,
            FOREIGN KEY (component_id) REFERENCES components(id)
        );
        """
    )

    # Insert component names
    components = [
        "foreign currency translation",
        "foreign currency hedges",
        "unrealized gain/ ( loss ) on securities",
        "unrecognized prior service cost and unrecognized gain/ ( loss ) in actuarial assumptions",
        "accumulated other comprehensive income",
    ]
    cur.executemany("INSERT INTO components(name) VALUES (?)", [(c,) for c in components])

    # Map component name -> id for convenience
    cur.execute("SELECT id, name FROM components")
    id_map = {name: cid for cid, name in cur.fetchall()}

    # 2008 balances (in millions)
    balances_2008 = {
        "foreign currency translation": 319.4,
        "foreign currency hedges": 33.0,
        "unrealized gain/ ( loss ) on securities": -1.3,
        "unrecognized prior service cost and unrecognized gain/ ( loss ) in actuarial assumptions": -111.1,
        "accumulated other comprehensive income": 240.0,
    }

    balance_rows = [
        (id_map[name], 2008, bal) for name, bal in balances_2008.items()
    ]

    cur.executemany(
        "INSERT INTO balances(component_id, year, balance) VALUES (?,?,?)",
        balance_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    build_database(db_path)


if __name__ == "__main__":
    main()