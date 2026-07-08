import argparse
import random
import sqlite3
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# synthetic_db_generator_augmented.py  – FIXED VERSION
# ---------------------------------------------------------------------------
# The previous iteration failed with the runtime error:
#     sqlite3.OperationalError: 5 values for 4 columns
# The bug was caused by an "INSERT ... VALUES (?,?,?,?,?)" statement targeting
# a table that has *exactly four* columns to be provided.  We now replace that
# statement with the correct 4-placeholder variant.
# ---------------------------------------------------------------------------

# -------------------------------  SCHEMA  ----------------------------------
SCHEMA_SQL = [
    # Companies table
    """
    CREATE TABLE IF NOT EXISTS companies (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        name        TEXT UNIQUE NOT NULL
    );
    """,

    # Energy-source dimension table
    """
    CREATE TABLE IF NOT EXISTS energy_sources (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        code        TEXT UNIQUE NOT NULL,   -- e.g. 'gas_oil'
        label       TEXT NOT NULL           -- human-readable label
    );
    """,

    # Capability broken down by company / year / source
    """
    CREATE TABLE IF NOT EXISTS capability_by_source (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        company_id    INTEGER NOT NULL,
        year          INTEGER NOT NULL,
        source_id     INTEGER NOT NULL,
        capability_mw REAL NOT NULL,
        FOREIGN KEY(company_id) REFERENCES companies(id),
        FOREIGN KEY(source_id)  REFERENCES energy_sources(id)
    );
    """,

    # Aggregate totals per company / year
    """
    CREATE TABLE IF NOT EXISTS company_totals (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        company_id    INTEGER NOT NULL,
        year          INTEGER NOT NULL,
        total_mw      REAL NOT NULL,
        FOREIGN KEY(company_id) REFERENCES companies(id)
    );
    """,
]

# --------------------------  CANONICAL DATA  -------------------------------
ENERGY_SOURCES: List[Tuple[str, str]] = [
    ("gas_oil", "Gas / Oil"),
    ("nuclear", "Nuclear"),
    ("coal", "Coal"),
    ("hydro", "Hydroelectric"),
    # Distractor sources (not relevant for the answer)
    ("wind", "Wind"),
    ("solar", "Solar"),
]

# Authoritative figures for fiscal-year 2008
REFERENCE_2008: Dict[str, Dict[str, Optional[float]]] = {
    "entergy arkansas": {
        "total": 4999,
        "gas_oil": 1883,
        "nuclear": 1839,
        "coal": 1207,
        "hydro": 70,
    },
    "entergy gulf states louisiana": {
        "total": 3574,
        "gas_oil": 2240,
        "nuclear": 971,
        "coal": 363,
    },
    "entergy louisiana": {
        "total": 5854,
        "gas_oil": 4685,
        "nuclear": 1169,
    },
    "entergy mississippi": {
        "total": 3224,
        "gas_oil": 2804,
        "coal": 420,
    },
    "entergy new orleans": {
        "total": 745,
        "gas_oil": 745,
    },
    "entergy texas": {
        "total": 2543,
        "gas_oil": 2274,
        "coal": 269,
    },
    "system energy": {
        "total": 1139,
        "nuclear": 1139,
    },
    "total": {
        "total": 22078,
        "gas_oil": 14631,
        "nuclear": 5118,
        "coal": 2259,
        "hydro": 70,
    },
}

# Additional irrelevant companies (noise)
DISTRACTOR_COMPANIES = [
    "acme utility services",
    "global power & light",
    "futura energy corp",
]

# --------------------------  DATA POPULATION  ------------------------------

def create_connection(db_path: Path) -> sqlite3.Connection:
    """Open (or create) a SQLite database and return the connection."""
    return sqlite3.connect(db_path)


def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    for ddl in SCHEMA_SQL:
        cur.execute(ddl)
    conn.commit()


def insert_energy_sources(conn: sqlite3.Connection) -> Dict[str, int]:
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO energy_sources(code, label) VALUES (?, ?)", ENERGY_SOURCES
    )
    conn.commit()

    cur.execute("SELECT id, code FROM energy_sources")
    return {code: eid for eid, code in cur.fetchall()}


def insert_companies(conn: sqlite3.Connection) -> Dict[str, int]:
    all_companies = list(REFERENCE_2008.keys()) + DISTRACTOR_COMPANIES
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO companies(name) VALUES (?)",
        [(name,) for name in all_companies],
    )
    conn.commit()

    cur.execute("SELECT id, name FROM companies")
    return {name: cid for cid, name in cur.fetchall()}


def _scale(value: float, factor: float) -> float:
    """Helper – scale a numeric value, keep one decimal place."""
    return round(value * factor, 1)


def populate_capabilities(
    conn: sqlite3.Connection,
    company_ids: Dict[str, int],
    source_ids: Dict[str, int],
):
    cur = conn.cursor()

    # 1️⃣  Insert authoritative 2008 data (both totals and by-source lines)
    for comp, data in REFERENCE_2008.items():
        cid = company_ids[comp]
        total_2008 = data["total"]
        cur.execute(
            "INSERT INTO company_totals(company_id, year, total_mw) VALUES (?,?,?)",
            (cid, 2008, total_2008),
        )
        for src_code, mw in data.items():
            if src_code == "total" or mw is None:
                continue
            sid = source_ids[src_code]
            cur.execute(
                "INSERT INTO capability_by_source(company_id, year, source_id, capability_mw) VALUES (?,?,?,?)",
                (cid, 2008, sid, mw),
            )

    # 2️⃣  Fabricate historical data for 2006 & 2007 (plus distractors)
    random.seed(42)
    for comp in company_ids.keys():
        cid = company_ids[comp]
        for year, factor in [(2006, 0.95), (2007, 0.97)]:
            if comp in REFERENCE_2008:
                base_total = REFERENCE_2008[comp]["total"]
                total = _scale(base_total, factor)
            else:
                total = round(random.uniform(500, 6000), 1)
            cur.execute(
                "INSERT OR IGNORE INTO company_totals(company_id, year, total_mw) VALUES (?,?,?)",
                (cid, year, total),
            )

            # Random per-source allocation ensuring the values sum ≈ total
            remaining = total
            breakdown: List[Tuple[str, float]] = []
            for idx, src_code in enumerate(["gas_oil", "nuclear", "coal", "hydro", "wind", "solar"]):
                if idx == 5:  # last iteration (solar) – whatever remains
                    mw = remaining
                else:
                    percentage = random.uniform(0.05, 0.35)
                    mw = _scale(total * percentage, 1)
                    remaining = max(0.0, remaining - mw)
                breakdown.append((src_code, mw))

            for src_code, mw in breakdown:
                sid = source_ids[src_code]
                cur.execute(
                    "INSERT OR IGNORE INTO capability_by_source(company_id, year, source_id, capability_mw) VALUES (?,?,?,?)",
                    (cid, year, sid, mw),
                )

    conn.commit()

# ---------------------------  ENTRY POINT  ----------------------------------

def build_database(db_path: Path):
    conn = create_connection(db_path)
    try:
        build_schema(conn)
        source_ids = insert_energy_sources(conn)
        company_ids = insert_companies(conn)
        populate_capabilities(conn, company_ids, source_ids)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite DB",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh
    build_database(db_path)
    print(f"Augmented synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()