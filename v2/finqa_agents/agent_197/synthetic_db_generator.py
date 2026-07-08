import argparse
import sqlite3
from pathlib import Path
from datetime import date

"""
Synthetic database generator for the base environment.
It creates a minimal SQLite database that contains exactly the
information required to answer the question:
"What is the length of the lease for Pilgrim (in years)?"

For this purpose we only need to know, for each nuclear power plant:
    * the date (or at least the year) the plant was acquired by Entergy
    * the license expiration date

The lease length can be inferred as the difference between these two
years.  To keep the schema realistic yet simple we store full ISO dates
(YYYY-MM-DD).  Additional rows for other power plants are added so the
database does not trivially expose only the sought record.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    """Create the tables necessary for the scenario."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS nuclear_plants (
            id                   INTEGER PRIMARY KEY AUTOINCREMENT,
            plant_name           TEXT UNIQUE NOT NULL,
            acquired_date        TEXT NOT NULL,   -- ISO format YYYY-MM-DD
            license_expiry_date  TEXT NOT NULL    -- ISO format YYYY-MM-DD
        );
        """
    )
    conn.commit()


def insert_seed_data(conn: sqlite3.Connection):
    """Populate the table with the relevant synthetic data."""
    plants = [
        # name,           acquired_date, license_expiry_date
        ("Pilgrim",        "1999-07-01",  "2012-06-30"),
        ("FitzPatrick",    "2000-11-15",  "2034-10-31"),
        ("Indian Point 3", "2000-11-15",  "2015-12-12"),
        ("Indian Point 2", "2001-09-10",  "2013-09-09"),
        ("Vermont Yankee", "2002-07-02",  "2032-03-21"),
        ("Palisades",      "2007-04-11",  "2031-03-20"),
    ]
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO nuclear_plants (plant_name, acquired_date, license_expiry_date)
        VALUES (?, ?, ?);
        """,
        plants,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        insert_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the generated SQLite database will be stored.",
    )
    args = parser.parse_args()
    main(Path(args.output))