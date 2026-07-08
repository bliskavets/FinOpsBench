import argparse
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple
import random

"""
Augmented Synthetic Database Generator for the contractual-obligations scenario
------------------------------------------------------------------------------
The original minimal schema stored every obligation directly in a single table.
To increase the level of indirection (and thus the reasoning difficulty for an
agent), we normalise the data into several related tables and add distractor
records that are *not* required to answer the target question.

Schema (ER-style)
-----------------
obligation_categories   (category_id PK, category_name)
obligation_types        (type_id PK, type_name, category_id FK)
obligation_snapshots    (snapshot_id PK, as_of_date TEXT)
obligation_amounts      (amount_id PK, type_id FK, snapshot_id FK, amount_millions)

Additional snapshots (2016-12-31 and 2018-12-29) and extra obligation types
(e.g. R&D commitments, environmental liabilities) are inserted to generate
irrelevant but plausible noise.

The *correct* path to the answer will still be obtainable by joining the four
core tables for the snapshot dated 2017-12-30 and the obligation type
"capital purchase obligations" plus the special "total" row.
"""

# ---------------------------------------------------------------------------
# Helper data for seeding
# ---------------------------------------------------------------------------
CORE_OBLIGATIONS_2017: List[Tuple[str, int]] = [
    ("operating lease obligations", 1245),
    ("capital purchase obligations", 12068),
    ("other purchase obligations and commitments", 2692),
    ("tax obligations", 6120),
    ("long-term debt obligations", 42278),
    ("other long-term liabilities", 1544),
    # keep a pre-calculated grand total in the data to simplify downstream tools
    ("total", 65947),
]

# Distractor obligation types not relevant to the current question
DISTRACTOR_TYPES: List[str] = [
    "research and development commitments",
    "environmental remediation liabilities",
]

# Simple deterministic pseudo-random helper (fixed seed for reproducibility)
_rand = random.Random(42)

def _random_amount(base: Tuple[int, int]) -> int:
    """Return a pseudo-random integer in the [low, high] range (millions)."""
    low, high = base
    return _rand.randint(low, high)

# ---------------------------------------------------------------------------
# Database construction routines
# ---------------------------------------------------------------------------

def build_schema(conn: sqlite3.Connection):
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS obligation_categories (
            category_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name   TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS obligation_types (
            type_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            type_name     TEXT UNIQUE NOT NULL,
            category_id   INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES obligation_categories (category_id)
        );

        CREATE TABLE IF NOT EXISTS obligation_snapshots (
            snapshot_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            as_of_date    TEXT UNIQUE NOT NULL  -- ISO format YYYY-MM-DD
        );

        CREATE TABLE IF NOT EXISTS obligation_amounts (
            amount_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            type_id          INTEGER NOT NULL,
            snapshot_id      INTEGER NOT NULL,
            amount_millions  INTEGER NOT NULL,
            FOREIGN KEY (type_id)     REFERENCES obligation_types (type_id),
            FOREIGN KEY (snapshot_id) REFERENCES obligation_snapshots (snapshot_id)
        );
        """
    )
    conn.commit()


def seed_reference_data(conn: sqlite3.Connection):
    """Insert static lookup rows for categories and obligation types."""

    # 1) Categories (intentionally broad)
    categories = {
        "lease": None,
        "purchase": None,
        "tax": None,
        "debt": None,
        "liability": None,
        "total": None,
        "misc": None,
    }
    conn.executemany(
        "INSERT OR IGNORE INTO obligation_categories (category_name) VALUES (?)",
        [(name,) for name in categories.keys()],
    )

    # Resolve category IDs
    cur = conn.execute("SELECT category_id, category_name FROM obligation_categories")
    for cid, cname in cur.fetchall():
        categories[cname] = cid

    # 2) Obligation types (core + distractors)
    type_rows: List[Tuple[str, int]] = [
        ("operating lease obligations", categories["lease"]),
        ("capital purchase obligations", categories["purchase"]),
        ("other purchase obligations and commitments", categories["purchase"]),
        ("tax obligations", categories["tax"]),
        ("long-term debt obligations", categories["debt"]),
        ("other long-term liabilities", categories["liability"]),
        ("total", categories["total"]),
        # distractors
        ("research and development commitments", categories["misc"]),
        ("environmental remediation liabilities", categories["misc"]),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO obligation_types (type_name, category_id) VALUES (?, ?)",
        type_rows,
    )
    conn.commit()


def _get_type_id(conn: sqlite3.Connection, type_name: str) -> int:
    cur = conn.execute(
        "SELECT type_id FROM obligation_types WHERE type_name = ?", (type_name,)
    )
    row = cur.fetchone()
    if not row:
        raise ValueError(f"Unknown obligation type: {type_name}")
    return row[0]


def _get_snapshot_id(conn: sqlite3.Connection, date_str: str) -> int:
    cur = conn.execute(
        "SELECT snapshot_id FROM obligation_snapshots WHERE as_of_date = ?", (date_str,)
    )
    row = cur.fetchone()
    if row:
        return row[0]
    # else insert
    conn.execute(
        "INSERT INTO obligation_snapshots (as_of_date) VALUES (?)", (date_str,)
    )
    conn.commit()
    return _get_snapshot_id(conn, date_str)


def seed_snapshot(conn: sqlite3.Connection, date_str: str, obligation_data: Dict[str, int]):
    """Record a full set of obligation amounts for a single snapshot."""
    snapshot_id = _get_snapshot_id(conn, date_str)

    amount_rows = []
    for type_name, amount in obligation_data.items():
        type_id = _get_type_id(conn, type_name)
        amount_rows.append((type_id, snapshot_id, amount))

    conn.executemany(
        """
        INSERT INTO obligation_amounts (type_id, snapshot_id, amount_millions)
        VALUES (?, ?, ?)
        """,
        amount_rows,
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """High-level data loader for all snapshots (2016, 2017, 2018)."""

    # Reference (ground-truth) snapshot: 2017-12-30
    seed_snapshot(conn, "2017-12-30", dict(CORE_OBLIGATIONS_2017))

    # Additional noisy snapshots ------------------------------------------------
    # 2016-12-31 (numbers loosely based on 2017 but scaled)
    obs_2016 = {}
    for name, amt in CORE_OBLIGATIONS_2017:
        # scale by 0.9-1.1 randomly
        factor = _rand.uniform(0.9, 1.1)
        obs_2016[name] = int(round(amt * factor))
    # plus distractors
    obs_2016["research and development commitments"] = _random_amount((500, 2000))
    obs_2016["environmental remediation liabilities"] = _random_amount((50, 400))
    seed_snapshot(conn, "2016-12-31", obs_2016)

    # 2018-12-29 (numbers scaled and shuffled)
    obs_2018 = {}
    for name, amt in CORE_OBLIGATIONS_2017:
        factor = _rand.uniform(0.95, 1.2)
        obs_2018[name] = int(round(amt * factor))
    obs_2018["research and development commitments"] = _random_amount((600, 2500))
    obs_2018["environmental remediation liabilities"] = _random_amount((60, 450))
    seed_snapshot(conn, "2018-12-29", obs_2018)


# ---------------------------------------------------------------------------
# Public interface: generator entry point
# ---------------------------------------------------------------------------

def generate(db_path: Path):
    """Build the SQLite database with the augmented schema and seed data."""
    if db_path.exists():
        db_path.unlink()  # Start fresh each time for idempotency

    conn = sqlite3.connect(db_path)
    try:
        build_schema(conn)
        seed_reference_data(conn)
        seed_data(conn)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# CLI wrapper
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance DB with multi-table schema."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create.",
    )
    args = parser.parse_args()

    generate(Path(args.output))


if __name__ == "__main__":
    main()
