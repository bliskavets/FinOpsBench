import argparse
import os
import sqlite3
from typing import List, Tuple


#######################################################################
# synthetic_db_generator_augmented.py
# --------------------------------------------------------------------
# This script creates a more elaborate SQLite database than the one
# produced in the "minimal" environment.  The goal is to introduce
# extra indirection and distracting data while still embedding the
# ground-truth information necessary to answer the question:
# "What is the average operating lease liability for 2014-2016?"
#
# Schema (simplified ER diagram):
#
#   lease_types(lease_type_id PK, lease_type_name TEXT)
#        |
#        | 1 .. *
#        v
#   leases(lease_id PK, lease_type_id FK, description TEXT)
#        |
#        | 1 .. *
#        v
#   lease_commitments(commitment_id PK, lease_id FK,
#                     fiscal_year TEXT, amount REAL)
#
# The operative data that leads to the correct answer are the
# commitments attached to the single "Operating Premises – Master"
# lease.  Additional leases of other (or even the same) types and their
# associated commitments are inserted as noise to lengthen the
# reasoning path and to entice poor-performing agents into incorrect
# branches.
#######################################################################

def _executescript(cursor: sqlite3.Cursor, script: str):
    """Utility wrapper around executescript with automatic stripping."""
    cursor.executescript(script.strip())


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    schema_ddl = """
    CREATE TABLE lease_types (
        lease_type_id   INTEGER PRIMARY KEY,
        lease_type_name TEXT NOT NULL UNIQUE
    );

    CREATE TABLE leases (
        lease_id       INTEGER PRIMARY KEY,
        lease_type_id  INTEGER NOT NULL REFERENCES lease_types(lease_type_id),
        description    TEXT
    );

    CREATE TABLE lease_commitments (
        commitment_id INTEGER PRIMARY KEY,
        lease_id      INTEGER NOT NULL REFERENCES leases(lease_id),
        fiscal_year   TEXT NOT NULL,
        amount        REAL NOT NULL -- in millions USD
    );
    """
    _executescript(cur, schema_ddl)
    conn.commit()


def insert_reference_data(conn: sqlite3.Connection):
    """Populate the tables with both the ground-truth data and additional noise."""
    cur = conn.cursor()

    # 1) Lease types
    lease_types = [
        (1, "operating_premises"),
        (2, "commodities"),
        (3, "equipment"),
        (4, "real_estate"),
    ]
    cur.executemany("INSERT INTO lease_types VALUES (?, ?);", lease_types)

    # 2) Leases (id, type_id, description)
    leases = [
        # The one that matters for the answer
        (1, 1, "Operating Premises – Master"),
        # Some additional operating premises leases w/ overlapping years but irrelevant amounts
        (2, 1, "Operating Premises – Asia Branch"),
        (3, 1, "Operating Premises – Legacy HQ"),
        # Non-operating leases for noise
        (4, 2, "Commodities Storage Units"),
        (5, 3, "IT Equipment Lease 2013 Cohort"),
        (6, 4, "Real Estate Investment Property"),
    ]
    cur.executemany("INSERT INTO leases VALUES (?, ?, ?);", leases)

    # 3) Commitments (commitment_id, lease_id, fiscal_year, amount)
    commitments: List[Tuple[int, int, str, float]] = []
    cid = 1
    # Ground-truth commitments for the master operating premises lease
    master_data = {
        "2014": 672.0,
        "2015": 656.0,
        "2016": 621.0,
        "2017": 554.0,
        "2018": 481.0,
        "thereafter": 2712.0,
    }
    for year, amt in master_data.items():
        commitments.append((cid, 1, year, amt))
        cid += 1

    # Add noisy commitments for other operating premises leases (different amounts)
    noisy_years = ["2014", "2015", "2016", "2017", "2018"]
    for lease_id in (2, 3):
        for y in noisy_years:
            commitments.append((cid, lease_id, y, 100.0 + 5 * lease_id))  # arbitrary noise
            cid += 1

    # Add commitments for non-operating leases across multiple years
    misc_years = ["2012", "2013", "2014", "2015", "2016", "2017", "2018", "thereafter"]
    for lease_id in (4, 5, 6):
        for y in misc_years:
            commitments.append((cid, lease_id, y, 50.0 + lease_id))  # more arbitrary noise
            cid += 1

    cur.executemany("INSERT INTO lease_commitments VALUES (?, ?, ?, ?);", commitments)
    conn.commit()


def create_database(db_path: str):
    # Ensure idempotency: remove old file if it exists
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        insert_reference_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to generate.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
