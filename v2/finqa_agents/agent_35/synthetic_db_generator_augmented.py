import argparse
import os
import random
import sqlite3
from typing import List, Dict

# ---------------------------------------------------------------------------
# AUGMENTED SYNTHETIC DATABASE GENERATOR
# ---------------------------------------------------------------------------
# Compared with the simple version, the augmented DB contains a richer schema
# and significantly more (mostly irrelevant) data that will make tool-based
# navigation harder for an agent.  The answer is still recoverable, but it
# requires additional hops (entity -> id lookup, year -> id lookup, then join
# on the returns table).
# ---------------------------------------------------------------------------

DB_DEFAULT_PATH = "synthetic_finance.db"

# Ground-truth data that are necessary to answer the target question
ESSENTIAL_RETURNS: Dict[str, Dict[int, float]] = {
    "state street corporation": {
        2007: 100,
        2008: 49,
        2009: 55,
        2010: 58,
        2011: 52,
        2012: 61,
    },
    "s&p 500 index": {
        2007: 100,
        2008: 63,
        2009: 80,
        2010: 92,
        2011: 94,
        2012: 109,
    },
    "s&p financial index": {
        2007: 100,
        2008: 45,
        2009: 52,
        2010: 59,
        2011: 49,
        2012: 63,
    },
}

# Additional noise entities to make the environment more challenging
NOISE_ENTITIES: List[str] = [
    "acme industrial corp",
    "global bank ltd",
    "universal insurance group",
    "north star realty",
    "tech innovators etf",
    "dow jones industrial average",
    "nasdaq composite index",
    "ftse 100 index",
]

# Years to populate for all entities (noise + essential). We intentionally
# extend far beyond the 2007-2012 window so that the correct information is
# buried amongst irrelevant rows.
ALL_YEARS: List[int] = list(range(2000, 2021))


def _init_db(conn: sqlite3.Connection):
    """Create all tables for the augmented schema."""
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE entities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            category TEXT NOT NULL         -- e.g. 'company', 'index', 'etf'
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id INTEGER NOT NULL,
            year_id INTEGER NOT NULL,
            cumulative_return REAL NOT NULL,
            FOREIGN KEY (entity_id) REFERENCES entities(id),
            FOREIGN KEY (year_id)  REFERENCES years(id)
        );
        """
    )

    # Optional lookup tables to add depth (not strictly needed for solution)
    cur.execute(
        """
        CREATE TABLE sectors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE entity_sector (
            entity_id INTEGER NOT NULL,
            sector_id INTEGER NOT NULL,
            PRIMARY KEY (entity_id, sector_id),
            FOREIGN KEY (entity_id) REFERENCES entities(id),
            FOREIGN KEY (sector_id)  REFERENCES sectors(id)
        );
        """
    )

    conn.commit()


def _populate_year_table(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO years (year) VALUES (?);",
        [(yr,) for yr in ALL_YEARS],
    )
    conn.commit()


def _get_year_id_map(conn: sqlite3.Connection) -> Dict[int, int]:
    cur = conn.cursor()
    cur.execute("SELECT id, year FROM years;")
    return {row[1]: row[0] for row in cur.fetchall()}


def _insert_entity(conn: sqlite3.Connection, name: str, category: str) -> int:
    cur = conn.cursor()
    cur.execute("INSERT INTO entities (name, category) VALUES (?, ?);", (name.lower(), category))
    conn.commit()
    return cur.lastrowid


def _populate_entities(conn: sqlite3.Connection) -> Dict[str, int]:
    """Insert all entities (essential + noise) and return a mapping name->id."""
    entity_id_map: Dict[str, int] = {}

    # Essential entities first
    for ent_name in ESSENTIAL_RETURNS.keys():
        entity_id_map[ent_name] = _insert_entity(conn, ent_name, "index" if "index" in ent_name else "company")

    # Noise entities
    for ent_name in NOISE_ENTITIES:
        entity_id_map[ent_name] = _insert_entity(conn, ent_name, "index" if "index" in ent_name or "etf" in ent_name else "company")

    return entity_id_map


def _populate_sector_data(conn: sqlite3.Connection, entity_id_map: Dict[str, int]):
    """Add sector information for extra complexity (not used by core tools)."""
    cur = conn.cursor()
    sectors = [
        "financials",
        "technology",
        "industrials",
        "real estate",
        "insurance",
        "health care",
    ]
    cur.executemany("INSERT INTO sectors (name) VALUES (?);", [(s,) for s in sectors])
    conn.commit()

    # Create a quick sector name -> id map
    cur.execute("SELECT id, name FROM sectors;")
    sector_map = {row[1]: row[0] for row in cur.fetchall()}

    random.seed(42)
    # Assign each entity between 1 and 2 random sectors
    for ent_name, ent_id in entity_id_map.items():
        chosen_sectors = random.sample(sectors, k=random.randint(1, 2))
        cur.executemany(
            "INSERT INTO entity_sector (entity_id, sector_id) VALUES (?, ?);",
            [(ent_id, sector_map[sec]) for sec in chosen_sectors],
        )
    conn.commit()


def _populate_returns(conn: sqlite3.Connection, entity_id_map: Dict[str, int], year_id_map: Dict[int, int]):
    cur = conn.cursor()
    random.seed(123)  # Deterministic noise generation

    # Insert essential data exactly as required by the question
    for ent_name, returns_by_year in ESSENTIAL_RETURNS.items():
        ent_id = entity_id_map[ent_name]
        for yr, val in returns_by_year.items():
            cur.execute(
                "INSERT INTO returns (entity_id, year_id, cumulative_return) VALUES (?,?,?);",
                (ent_id, year_id_map[yr], val),
            )

    # Insert random data for missing years of essential entities + all years for noise entities
    for ent_name, ent_id in entity_id_map.items():
        for yr in ALL_YEARS:
            # Skip if already inserted (for essential years)
            if ent_name in ESSENTIAL_RETURNS and yr in ESSENTIAL_RETURNS[ent_name]:
                continue
            # Generate a pseudo realistic cumulative return value between 20 and 200
            noise_val = round(random.uniform(20, 200), 1)
            cur.execute(
                "INSERT INTO returns (entity_id, year_id, cumulative_return) VALUES (?,?,?);",
                (ent_id, year_id_map[yr], noise_val),
            )

    conn.commit()


def create_augmented_db(db_path: str = DB_DEFAULT_PATH):
    # Ensure idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)

    try:
        _init_db(conn)
        _populate_year_table(conn)
        eid_map = _populate_entities(conn)
        yid_map = _get_year_id_map(conn)
        _populate_sector_data(conn, eid_map)
        _populate_returns(conn, eid_map, yid_map)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# MAIN ENTRYPOINT
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default=DB_DEFAULT_PATH, help="Output SQLite DB path")
    args = parser.parse_args()

    create_augmented_db(args.output)
    print(f"Augmented synthetic database created at {args.output}")