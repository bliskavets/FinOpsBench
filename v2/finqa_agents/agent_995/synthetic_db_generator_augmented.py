import argparse
import sqlite3
from pathlib import Path

"""
Augmented synthetic-database generator for the Loews-Hotels scenario.

The basic version stored everything inside one table.  To make the
reasoning path longer – and therefore harder for an agent – we split the
information across several related tables and add extra, potentially
misleading, data.  The augmented schema is *still* sufficient to derive
the answer, but now requires at least two SQL joins (and therefore at
least two tool calls in the tool layer that will be provided separately).

Schema Overview
---------------
1. hotels
    id              INTEGER PRIMARY KEY
    name            TEXT UNIQUE
    location        TEXT
    segment         TEXT            -- e.g., "owned", "leased", "managed"

2. contracts
    contract_id     INTEGER PRIMARY KEY
    hotel_id        INTEGER NOT NULL  REFERENCES hotels(id)
    contract_type   TEXT              -- management, lease, etc.
    start_year      INTEGER
    expiry_year     INTEGER           -- base year BEFORE renewal
    can_renew       INTEGER           -- 0/1 flag

3. renewal_terms
    contract_id     INTEGER NOT NULL  REFERENCES contracts(contract_id)
    renewal_seq     INTEGER           -- 1, 2, 3 … (allows multi-step renewals)
    length_years    INTEGER           -- years added by this renewal
    UNIQUE(contract_id, renewal_seq)

Irrelevant data rows (noise) are included in *renewal_terms* so that the
agent must pick the row that corresponds to the active renewal sequence
(we purposefully use renewal_seq = 1 for the valid renewal and higher
numbers for hypothetical renewals that *did not* take effect).
"""

# ---------------------------------------------------------------------------
# Source data (compiled from the scenario description)
# ---------------------------------------------------------------------------

augmented_hotels = [
    # name, location, segment
    ("Loews Annapolis Hotel", "Annapolis, MD", "owned"),
    ("Loews Coronado Bay", "San Diego, CA", "leased"),
    ("Loews Denver Hotel", "Denver, CO", "owned"),
    ("The Don Cesar", "St. Pete Beach, FL", "managed"),
    ("Hard Rock Hotel (Universal Orlando)", "Orlando, FL", "managed"),
    ("Loews Lake Las Vegas", "Henderson, NV", "managed"),
    ("Loews Le Concorde Hotel", "Quebec City, Canada", "leased"),
    ("The Madison – A Loews Hotel", "Washington, DC", "managed"),
    ("Loews Miami Beach Hotel", "Miami Beach, FL", "owned"),
    ("Loews New Orleans Hotel", "New Orleans, LA", "managed"),
    ("Loews Philadelphia Hotel", "Philadelphia, PA", "owned"),
    ("Loews Portofino Bay Hotel (Universal Orlando)", "Orlando, FL", "managed"),
    ("Loews Regency Hotel", "New York, NY", "leased"),
    ("Loews Royal Pacific Resort (Universal Orlando)", "Orlando, FL", "managed"),
    ("Loews Santa Monica Beach Hotel", "Santa Monica, CA", "managed"),  # <- target
    ("Loews Vanderbilt Hotel", "Nashville, TN", "owned"),
    ("Loews Ventana Canyon", "Tucson, AZ", "managed"),
    ("Loews Hotel Vogue", "Montreal, Canada", "owned"),
]

# contracts: hotel_index, contract_type, start, expiry, can_renew
augmented_contracts = [
    # (index in augmented_hotels, type, start_year, expiry_year, can_renew)
    (1, "land lease", 2004, 2034, 0),
    (7, "management", 2006, 2021, 0),
    (9, "management", 2003, 2018, 0),
    (12, "land lease", 1966, 2013, 1),
    # --- Santa Monica Beach (our target) uses two contracts: a superseded one and the active one ---
    (14, "management", 1989, 2010, 1),  # old, no longer active, renewal executed in 2005 for 3 yrs
    (14, "management", 2010, 2018, 1),  # active base contract – renewal length stored below
]

# renewal terms: we purposely add irrelevant renewals that should be ignored.
# (contract_index in augmented_contracts list, renewal_seq, years)
augmented_renewals = [
    # Irrelevant: hypothetical second renewal to old contract
    (4, 2, 2),
    # Irrelevant: renewal that didn’t take effect for Regency
    (3, 2, 5),
    # Relevant: FIRST renewal for Santa Monica current contract
    (5, 1, 5),  # this is the renewal that matters -> 2018 + 5 = 2023
    # Extra noise
    (0, 1, 0),
    (2, 1, 0),
]

# ---------------------------------------------------------------------------
# Database builder helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE hotels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            location TEXT,
            segment TEXT
        );

        CREATE TABLE contracts (
            contract_id INTEGER PRIMARY KEY AUTOINCREMENT,
            hotel_id INTEGER NOT NULL REFERENCES hotels(id),
            contract_type TEXT,
            start_year INTEGER,
            expiry_year INTEGER,
            can_renew INTEGER CHECK (can_renew IN (0,1))
        );

        CREATE TABLE renewal_terms (
            contract_id INTEGER NOT NULL REFERENCES contracts(contract_id),
            renewal_seq INTEGER NOT NULL,
            length_years INTEGER NOT NULL,
            PRIMARY KEY (contract_id, renewal_seq)
        );
        """
    )
    conn.commit()


def populate_tables(conn: sqlite3.Connection):
    # Insert hotels and build a mapping from index -> actual auto id
    hotel_id_map = {}
    cur = conn.cursor()
    for idx, (name, loc, seg) in enumerate(augmented_hotels):
        cur.execute(
            "INSERT INTO hotels (name, location, segment) VALUES (?, ?, ?);",
            (name, loc, seg),
        )
        hotel_id_map[idx] = cur.lastrowid
    conn.commit()

    # Insert contracts
    contract_id_map = {}
    for c_idx, (hotel_idx, ctype, start, expiry, can_renew) in enumerate(augmented_contracts):
        cur.execute(
            """
            INSERT INTO contracts (hotel_id, contract_type, start_year, expiry_year, can_renew)
            VALUES (?, ?, ?, ?, ?);
            """,
            (hotel_id_map[hotel_idx], ctype, start, expiry, can_renew),
        )
        contract_id_map[c_idx] = cur.lastrowid
    conn.commit()

    # Insert renewal_terms rows
    for contract_idx, seq, years in augmented_renewals:
        cur.execute(
            "INSERT OR IGNORE INTO renewal_terms (contract_id, renewal_seq, length_years) VALUES (?,?,?);",
            (contract_id_map[contract_idx], seq, years),
        )
    conn.commit()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate the AUGMENTED synthetic finance DB for Loews Hotels scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB file to create.")
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate_tables(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic DB created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()