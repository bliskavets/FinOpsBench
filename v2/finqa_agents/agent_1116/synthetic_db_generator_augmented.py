"""synthetic_db_generator_augmented.py

Creates a *richer* SQLite database modelling Union Pacific (and a distractor
rail-road) with a schema that forces an agent to take multiple hops when
answering: «For 2009, what was freight revenue per route mile?».

Key modelling choices
---------------------
1. *Commodity-level* revenue is stored, not the pre-aggregated total, so an
   agent must SUM over six rows to obtain 2009 freight revenue.
2. Route miles are stored *per operating segment*; obtaining the grand total
   requires another SUM across three segments.
3. An additional company ("Burlington Northern") and additional years are
   inserted to add noise.

Schema
------
Companies(id PK, name)
Segments(id PK, name)
RouteMiles(company_id, segment_id, year, miles, PK=all 3 FKs)
CommodityRevenues(company_id, year, commodity, revenue_millions, PK=all 3)

Run the module as a script to produce `synthetic_finance.db` (or a custom path
via `--output`).
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path
from typing import Iterable, Tuple

# ---------------------------------------------------------------------------
# Constants – the ground-truth figures taken from the prompt
# ---------------------------------------------------------------------------
UP_SEGMENT_MILES_2009: dict[str, int] = {
    "Pacific": 10500,
    "Gulf": 9000,
    "Midwest": 12594,  # 10 500 + 9 000 + 12 594 = 32 094
}

UP_COMMODITY_REVENUES_2009: dict[str, int] = {
    "agricultural": 2666,
    "automotive": 854,
    "chemicals": 2102,
    "energy": 3118,
    "industrial products": 2147,
    "intermodal": 2486,
}

# Some irrelevant / distractor numbers for 2008 and another company
DUMMY_SEGMENT_MILES_2008 = {
    "Pacific": 10400,
    "Gulf": 8900,
    "Midwest": 12450,
}

DUMMY_COMMODITY_REVENUES_2008 = {
    "agricultural": 3174,
    "automotive": 1344,
    "chemicals": 2494,
    "energy": 3810,
    "industrial products": 3273,
    "intermodal": 3023,
}

# Totally fake data for Burlington Northern (distractor)
BN_SEGMENT_MILES_2009 = {"Northern": 23000, "Southern": 19000, "Central": 5000}
BN_COMMODITY_REVENUES_2009 = {
    "agricultural": 2100,
    "automotive": 900,
    "chemicals": 1800,
    "energy": 2900,
    "industrial products": 2000,
    "intermodal": 2500,
}


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _execmany(cur: sqlite3.Cursor, sql: str, params: Iterable[Tuple]):
    """Thin wrapper around `executemany` with `commit` after insertion."""
    cur.executemany(sql, params)


# ---------------------------------------------------------------------------
# Build DB
# ---------------------------------------------------------------------------

def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------
    # Schema
    # ---------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS Companies (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS Segments (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS RouteMiles (
            company_id  INTEGER NOT NULL,
            segment_id  INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            miles       INTEGER NOT NULL,
            PRIMARY KEY(company_id, segment_id, year),
            FOREIGN KEY(company_id) REFERENCES Companies(id),
            FOREIGN KEY(segment_id) REFERENCES Segments(id)
        );

        CREATE TABLE IF NOT EXISTS CommodityRevenues (
            company_id        INTEGER NOT NULL,
            year              INTEGER NOT NULL,
            commodity         TEXT NOT NULL,
            revenue_millions  INTEGER NOT NULL,
            PRIMARY KEY(company_id, year, commodity),
            FOREIGN KEY(company_id) REFERENCES Companies(id)
        );
        """
    )

    # ---------------------------------------------------------------
    # Reference data – Companies & Segments
    # ---------------------------------------------------------------
    companies = [
        ("Union Pacific",),
        ("Burlington Northern",),  # distractor
    ]
    _execmany(cur, "INSERT OR IGNORE INTO Companies(name) VALUES (?);", companies)

    segments = [(name,) for name in {"Pacific", "Gulf", "Midwest", "Northern", "Southern", "Central"}]
    _execmany(cur, "INSERT OR IGNORE INTO Segments(name) VALUES (?);", segments)

    # Convenience: fetch ids into dicts for later inserts
    cur.execute("SELECT id, name FROM Companies;")
    company_id = {name: cid for cid, name in cur.fetchall()}

    cur.execute("SELECT id, name FROM Segments;")
    segment_id = {name: sid for sid, name in cur.fetchall()}

    # ---------------------------------------------------------------
    # Insert **Union Pacific** 2009 (ground truth) & 2008 (noise)
    # ---------------------------------------------------------------
    rm_rows = []
    for seg, miles in UP_SEGMENT_MILES_2009.items():
        rm_rows.append((company_id["Union Pacific"], segment_id[seg], 2009, miles))
    for seg, miles in DUMMY_SEGMENT_MILES_2008.items():
        rm_rows.append((company_id["Union Pacific"], segment_id[seg], 2008, miles))

    _execmany(cur, """
        INSERT OR REPLACE INTO RouteMiles(company_id, segment_id, year, miles)
        VALUES (?, ?, ?, ?);
    """, rm_rows)

    cr_rows = []
    for commodity, rev in UP_COMMODITY_REVENUES_2009.items():
        cr_rows.append((company_id["Union Pacific"], 2009, commodity, rev))
    for commodity, rev in DUMMY_COMMODITY_REVENUES_2008.items():
        cr_rows.append((company_id["Union Pacific"], 2008, commodity, rev))

    _execmany(cur, """
        INSERT OR REPLACE INTO CommodityRevenues(company_id, year, commodity, revenue_millions)
        VALUES (?, ?, ?, ?);
    """, cr_rows)

    # ---------------------------------------------------------------
    # Insert **Burlington Northern** 2009 (complete distractor)
    # ---------------------------------------------------------------
    bn_rm_rows = [
        (company_id["Burlington Northern"], segment_id[seg], 2009, miles)
        for seg, miles in BN_SEGMENT_MILES_2009.items()
    ]
    _execmany(cur,
        "INSERT OR REPLACE INTO RouteMiles(company_id, segment_id, year, miles) VALUES (?, ?, ?, ?);",
        bn_rm_rows,
    )

    bn_cr_rows = [
        (company_id["Burlington Northern"], 2009, commodity, rev)
        for commodity, rev in BN_COMMODITY_REVENUES_2009.items()
    ]
    _execmany(cur,
        "INSERT OR REPLACE INTO CommodityRevenues(company_id, year, commodity, revenue_millions) VALUES (?, ?, ?, ?);",
        bn_cr_rows,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented finance DB for Union Pacific scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite DB file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    if db_path.exists():
        db_path.unlink()  # start with a clean slate so old schema does not leak through
    build_database(db_path)


if __name__ == "__main__":
    main()
