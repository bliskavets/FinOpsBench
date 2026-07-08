import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic database generator (base version)
# ---------------------------------------------------------------------------
# This script builds the minimal SQLite database required to be able to answer
# the question: "what percent of the total owned and leased capability is owned
# by entergy louisiana?"  
#
# A single table storing the capability (in MW) for each company together with
# a pre-calculated "total" row is sufficient.  
# In later steps an augmented version of this generator will introduce extra
# tables / data to make the environment more challenging.
# ---------------------------------------------------------------------------

def create_connection(db_path: Path):
    """Create a connection to the SQLite database (and the file if necessary)."""
    conn = sqlite3.connect(db_path)
    return conn


def build_schema(conn: sqlite3.Connection):
    """Create the schema needed for the base environment."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS company_capabilities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT UNIQUE NOT NULL,
            total_mw REAL NOT NULL,
            gas_oil_mw REAL,
            nuclear_mw REAL,
            coal_mw REAL,
            hydro_mw REAL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Populate the table with the synthetic data taken from the scenario."""
    data_rows = [
        ("entergy arkansas", 4999, 1883, 1839, 1207, 70),
        ("entergy gulf states louisiana", 3574, 2240, 971, 363, None),
        ("entergy louisiana", 5854, 4685, 1169, None, None),
        ("entergy mississippi", 3224, 2804, None, 420, None),
        ("entergy new orleans", 745, 745, None, None, None),
        ("entergy texas", 2543, 2274, None, 269, None),
        ("system energy", 1139, None, 1139, None, None),
        ("total", 22078, 14631, 5118, 2259, 70),
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO company_capabilities
            (company_name, total_mw, gas_oil_mw, nuclear_mw, coal_mw, hydro_mw)
        VALUES (?, ?, ?, ?, ?, ?);
        """,
        data_rows,
    )
    conn.commit()


def build_database(db_path: Path):
    conn = create_connection(db_path)
    try:
        build_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for the task.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Where to write the SQLite database file.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    build_database(db_path)
    print(f"Synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()