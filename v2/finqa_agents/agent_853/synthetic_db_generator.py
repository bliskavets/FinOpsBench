import argparse
import sqlite3

"""
Synthetic DB generator (initial, non-augmented).

It creates the minimum schema that is needed to answer the question
"What percent of storage facilities are liquid terminals?".

Schema
======
facility_counts
    id               INTEGER PRIMARY KEY AUTOINCREMENT
    facility_type    TEXT               -- e.g. "Liquids Terminals"
    facility_count   INTEGER            -- how many such facilities
    capacity_mmbbl   REAL               -- capacity (unused for the question but kept for realism)

Only three rows are loaded, mirroring the markdown table embedded in the
original scenario.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS facility_counts (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            facility_type  TEXT NOT NULL,
            facility_count INTEGER NOT NULL,
            capacity_mmbbl REAL
        );
        """
    )
    conn.commit()


def load_initial_data(conn: sqlite3.Connection):
    records = [
        ("Liquids Terminals", 52, 89.6),
        ("Bulk Terminals", 34, 2014.0),
        ("Jones Act Tankers", 16, 5.3),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO facility_counts (facility_type, facility_count, capacity_mmbbl) VALUES (?,?,?)",
        records,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the task")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Create (or overwrite) database
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        load_initial_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
