import argparse
import os
import sqlite3
from pathlib import Path
from typing import List, Tuple


###############################################################################
# Synthetic DB (augmented version) generator
# ------------------------------------------
# Compared to the minimal DB, we introduce a richer schema with two tables:
#   1. instruments(id, name)
#   2. hedge_records(id, instrument_id, designation_type, notional_amount_million, as_of_date)
#
# The split forces agents to perform an additional hop: obtain ids from one
# table, then look-up notionals in the other.  We also seed many distractor
# rows (extra instruments, additional dates, multiple hedges per designation)
# so that the correct answer remains reachable yet hidden in a larger search
# space.
###############################################################################


INSTRUMENTS: List[Tuple[str]] = [
    ("Interest rate swap agreements",),          # id will be 1
    ("Analog Devices Inc. notes",),              # id will be 2
    ("Undesignated commodity hedge portfolio",), # id will be 3 (distractor)
    ("FX forward contracts",),                   # id will be 4 (distractor)
    ("Cross-currency swaps",),                   # id will be 5 (distractor)
    ("Commodity option contracts",),             # id will be 6 (distractor)
]

# Each hedge record: (instrument_id, designation_type, notional_amount_million, as_of_date)
HEDGE_RECORDS: List[Tuple[int, str, float, str]] = [
    # --- Relevant records (as_of_date 2009-10-31) ----------------------------------
    (1, "fair_value", 375.0, "2009-10-31"),   # correctly designated hedge #1
    (2, "cash_flow", 128.0, "2009-10-31"),   # correctly designated hedge #2

    # --- Distractors with SAME DATE ------------------------------------------------
    (3, "undesignated", 38.0, "2009-10-31"),
    (4, "cash_flow", 50.0, "2009-10-31"),
    (5, "fair_value", 210.0, "2009-10-31"),
    (6, "cash_flow", 20.0, "2009-10-31"),

    # --- Additional dates to enlarge the search space -----------------------------
    (1, "fair_value", 400.0, "2010-10-31"),
    (2, "cash_flow", 140.0, "2010-10-31"),
    (5, "fair_value", 190.0, "2010-10-31"),
    (4, "cash_flow", 60.0, "2010-10-31"),
    (6, "cash_flow", 22.0, "2010-10-31"),
]

###############################################################################
# Helper functions
###############################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS instruments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS hedge_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            instrument_id INTEGER NOT NULL,
            designation_type TEXT NOT NULL,  -- fair_value / cash_flow / undesignated / etc.
            notional_amount_million REAL NOT NULL,
            as_of_date TEXT NOT NULL,        -- ISO format date, stored as TEXT
            FOREIGN KEY (instrument_id) REFERENCES instruments(id)
        );
        """
    )
    conn.commit()


def populate(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Populate instruments table and keep mapping id -> rowid assigned by SQLite.
    cur.executemany("INSERT OR IGNORE INTO instruments(name) VALUES (?);", INSTRUMENTS)

    # Retrieve the mapping from name to id in case rowids differ from comment order.
    cur.execute("SELECT id, name FROM instruments;")
    id_from_name = {name: _id for _id, name in cur.fetchall()}

    # Build hedge_records rows using correct ids.
    records_resolved = []
    for instrument_id, designation_type, notional, date in HEDGE_RECORDS:
        # Instrument IDs in HEDGE_RECORDS are 1-based matching insertion order above
        # but we re-map to ensure integrity if SQLite assigned different ones.
        name_ref = INSTRUMENTS[instrument_id - 1][0]
        real_id = id_from_name[name_ref]
        records_resolved.append((real_id, designation_type, notional, date))

    cur.executemany(
        """
        INSERT INTO hedge_records (
            instrument_id, designation_type, notional_amount_million, as_of_date
        ) VALUES (?, ?, ?, ?);
        """,
        records_resolved,
    )
    conn.commit()


###############################################################################
# Entry-point
###############################################################################

def generate_database(db_path: Path):
    # Delete existing db if present to ensure deterministic regeneration.
    if db_path.exists():
        db_path.unlink()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_database(Path(args.output))


if __name__ == "__main__":
    main()
