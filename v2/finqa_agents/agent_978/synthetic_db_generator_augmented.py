import argparse
import random
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

"""
Augmented Synthetic DB Generator (FIXED)
---------------------------------------
This version fixes the UNIQUE-constraint error that occurred in the previous
iteration.  The problem was that the table `fx_rates` used `date` as the sole
PRIMARY KEY, yet we attempted to insert *multiple* currencies for the same
calendar date.  The schema has been corrected so that the *combination*
(date, currency) is the primary key.  All other logic remains unchanged.
"""

# --------------------------------------------------------------------------------------
# Core data required to keep the correct answer intact
# --------------------------------------------------------------------------------------
YEARS_CORE = [2011, 2012, 2013, 2014, 2015, 9999]  # 9999 encodes "thereafter"
RAW_OBLIGATIONS: Dict[str, List[int]] = {
    "bank":           [35066, 38280,  8013,  7620,  6380, 17875],
    "non-bank":       [15213, 25950,  7858,  5187,  3416, 18381],
    "parent company": [21194, 30004, 21348, 19096, 12131, 88171],
}

EXTRA_ENTITIES = [
    "investment arm",
    "wealth management",
    "private banking",
    "consumer finance",
    "brokerage services",
]

ALL_YEARS_EXTENDED = list(range(2009, 2017)) + [9999]

random.seed(42)  # deterministic noise for reproducibility

# ==============================================================================
# Schema helpers
# ==============================================================================

def create_schema(conn: sqlite3.Connection):
    """Create all tables for the augmented schema (fixed version)."""

    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS entities (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT UNIQUE NOT NULL,
            category   TEXT,
            parent_id  INTEGER REFERENCES entities(id)
        );

        CREATE TABLE IF NOT EXISTS obligations (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id       INTEGER NOT NULL REFERENCES entities(id),
            year            INTEGER NOT NULL,
            amount_millions REAL    NOT NULL
        );

        CREATE TABLE IF NOT EXISTS obligation_breakdown (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            obligation_id   INTEGER NOT NULL REFERENCES obligations(id),
            component       TEXT    NOT NULL,
            currency        TEXT    NOT NULL,
            amount_millions REAL    NOT NULL
        );

        /*
         * FIX  ✅  — primary key now covers both *date* and *currency* so that
         * each currency on a given date forms a unique row.
         */
        CREATE TABLE IF NOT EXISTS fx_rates (
            date     TEXT NOT NULL,
            currency TEXT NOT NULL,
            usd_rate REAL NOT NULL,
            PRIMARY KEY (date, currency)
        );
        """
    )
    conn.commit()

# ==============================================================================
# Insert helpers
# ==============================================================================

def insert_entity(conn: sqlite3.Connection, name: str, category: str = "core", parent_id: int = None) -> int:
    cur = conn.execute(
        "INSERT INTO entities (name, category, parent_id) VALUES (?, ?, ?);",
        (name, category, parent_id),
    )
    return cur.lastrowid


def insert_obligation(conn: sqlite3.Connection, entity_id: int, year: int, amount: float) -> int:
    cur = conn.execute(
        "INSERT INTO obligations (entity_id, year, amount_millions) VALUES (?, ?, ?);",
        (entity_id, year, amount),
    )
    return cur.lastrowid


def insert_breakdown_rows(conn: sqlite3.Connection, obligation_id: int, total_amount: float):
    """Split `total_amount` into principal & interest (90/10) and insert rows."""
    principal = round(total_amount * 0.9, 2)
    interest  = round(total_amount - principal, 2)
    for component, amt in (("principal", principal), ("interest", interest)):
        currency = random.choice(["USD", "EUR", "GBP", "JPY"])
        conn.execute(
            """
            INSERT INTO obligation_breakdown
                   (obligation_id, component, currency, amount_millions)
            VALUES (?, ?, ?, ?);
            """,
            (obligation_id, component, currency, amt),
        )

# ==============================================================================
# Population routines
# ==============================================================================

def populate_core_entities(conn: sqlite3.Connection) -> Dict[str, int]:
    ids: Dict[str, int] = {}
    for nm in RAW_OBLIGATIONS.keys():
        ids[nm] = insert_entity(conn, nm, category="core")

    # Aggregate entity "total"
    ids["total"] = insert_entity(conn, "total", category="aggregate")
    return ids


def populate_core_obligations(conn: sqlite3.Connection, entity_ids: Dict[str, int]):
    # Bank / non-bank / parent company rows
    for entity, amounts in RAW_OBLIGATIONS.items():
        eid = entity_ids[entity]
        for yr, amt in zip(YEARS_CORE, amounts):
            ob_id = insert_obligation(conn, eid, yr, amt)
            insert_breakdown_rows(conn, ob_id, amt)

    # Calculated totals
    total_eid = entity_ids["total"]
    for idx, yr in enumerate(YEARS_CORE):
        bank_amt   = RAW_OBLIGATIONS["bank"][idx]
        nb_amt     = RAW_OBLIGATIONS["non-bank"][idx]
        parent_amt = RAW_OBLIGATIONS["parent company"][idx]
        total_amt  = bank_amt + nb_amt + parent_amt
        ob_id = insert_obligation(conn, total_eid, yr, total_amt)
        insert_breakdown_rows(conn, ob_id, total_amt)


def populate_extra_noise(conn: sqlite3.Connection):
    """Insert irrelevant entities, obligations, and FX rates."""

    # 1️⃣  Extra entities
    extra_ids: List[Tuple[str, int]] = []
    for nm in EXTRA_ENTITIES:
        eid = insert_entity(conn, nm, category="auxiliary", parent_id=None)
        extra_ids.append((nm, eid))

    # 2️⃣  Obligations for extra entities
    for _, eid in extra_ids:
        for yr in ALL_YEARS_EXTENDED:
            amt = round(random.uniform(0, 5000), 2)
            ob_id = insert_obligation(conn, eid, yr, amt)
            insert_breakdown_rows(conn, ob_id, amt)

    # 3️⃣  FX rates (irrelevant but noisy)
    for year in range(2010, 2016):
        for month in range(1, 13):
            date_str = f"{year:04d}-{month:02d}-15"
            for curr in ["EUR", "GBP", "JPY"]:
                rate = round(random.uniform(0.4, 1.5), 4)
                conn.execute(
                    "INSERT OR REPLACE INTO fx_rates (date, currency, usd_rate) VALUES (?, ?, ?);",
                    (date_str, curr, rate),
                )

    conn.commit()

# ==============================================================================
# Entry-point
# ==============================================================================

def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB (fixed).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Start from a clean slate every time
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        ids = populate_core_entities(conn)
        populate_core_obligations(conn, ids)
        populate_extra_noise(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic DB successfully generated at {db_path.resolve()}")


if __name__ == "__main__":
    main()
