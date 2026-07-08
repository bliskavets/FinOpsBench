import argparse
import os
import sqlite3
from typing import Dict, Tuple, List

"""
Augmented synthetic DB generator
--------------------------------
This file builds a *richer* schema than the initial version.  The goal is to
keep the answer to the benchmark question reachable yet require the agent to
navigate additional indirections (multiple tables, split fee components, unit
conversion, noise data, etc.).
"""

# ---------------------------------------------------------------------------
# Synthetic raw data definitions
# ---------------------------------------------------------------------------

# NOTE: values for the relevant categories (management / leasing /
# construction_and_development) were split into multiple sub-components so that
# an agent must aggregate them to recover the original numbers used in the
# simple environment.

FEE_COMPONENTS: List[Tuple[int, str, str, float, str]] = [
    # year, category, component, amount, unit_name
    # ------------- 2016 (benchmark target year) -------------
    (2016, "management", "base", 3.5, "million"),
    (2016, "management", "bonus", 1.0, "million"),
    (2016, "leasing", "base", 1.8, "million"),
    (2016, "leasing", "bonus", 0.6, "million"),
    (2016, "construction_and_development", "base", 5.0, "million"),
    (2016, "construction_and_development", "incentive", 3.0, "million"),

    # ------------- 2015 (noise + consistency) -------------
    (2015, "management", "base", 5.3, "million"),
    (2015, "management", "bonus", 1.5, "million"),  # 5.3 + 1.5 = 6.8
    (2015, "leasing", "base", 2.1, "million"),
    (2015, "leasing", "bonus", 0.9, "million"),      # 2.1 + 0.9 = 3.0
    (2015, "construction_and_development", "base", 4.0, "million"),
    (2015, "construction_and_development", "incentive", 2.1, "million"),  # 6.1 total

    # ------------- 2014 -------------
    (2014, "management", "base", 6.5, "million"),
    (2014, "management", "bonus", 2.0, "million"),  # 8.5
    (2014, "leasing", "base", 2.5, "million"),
    (2014, "leasing", "bonus", 0.9, "million"),      # 3.4
    (2014, "construction_and_development", "base", 3.7, "million"),
    (2014, "construction_and_development", "incentive", 2.1, "million"),  # 5.8

    # ------------- Irrelevant noise categories (trap data) -------------
    (2016, "consulting", "advisory", 750, "thousand"),
    (2016, "maintenance", "repairs", 1.2, "million"),
    (2015, "consulting", "advisory", 900, "thousand"),
    (2014, "maintenance", "repairs", 950, "thousand"),
]

UNIT_DEFINITIONS: List[Tuple[str, float]] = [
    ("million", 1.0),          # already expressed in millions
    ("thousand", 0.001),       # convert thousands → millions by /1000
    ("dollar", 1e-6),          # convert plain dollars → millions
]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor) -> None:
    """Create tables for the augmented schema."""
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS units (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            multiplier  REAL NOT NULL       -- factor to convert to *millions*
        );

        CREATE TABLE IF NOT EXISTS fee_categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS fees (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id   INTEGER NOT NULL REFERENCES fee_categories(id),
            year          INTEGER NOT NULL,
            component     TEXT NOT NULL,
            amount_raw    REAL NOT NULL,
            unit_id       INTEGER NOT NULL REFERENCES units(id),
            -- Convenience computed column (redundant but speeds up queries)
            amount_million REAL NOT NULL,
            UNIQUE(category_id, year, component)
        );

        -- Example additional noise table (never needed for the answer)
        CREATE TABLE IF NOT EXISTS expenses (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            year   INTEGER,
            amount REAL,
            description TEXT
        );
        """
    )


def _populate_units(cur: sqlite3.Cursor) -> Dict[str, int]:
    """Insert unit rows and return mapping name→id."""
    cur.executemany(
        "INSERT OR IGNORE INTO units (name, multiplier) VALUES (?, ?);",
        UNIT_DEFINITIONS,
    )
    cur.execute("SELECT id, name FROM units;")
    return {name: uid for uid, name in cur.fetchall()}


def _populate_categories(cur: sqlite3.Cursor) -> Dict[str, int]:
    """Insert fee category rows and return mapping name→id."""
    unique_cats = sorted({row[1] for row in FEE_COMPONENTS})
    cur.executemany(
        "INSERT OR IGNORE INTO fee_categories (name) VALUES (?);",
        [(c,) for c in unique_cats],
    )
    cur.execute("SELECT id, name FROM fee_categories;")
    return {name: cid for cid, name in cur.fetchall()}


def _populate_fee_components(cur: sqlite3.Cursor, unit_ids: Dict[str, int], cat_ids: Dict[str, int]) -> None:
    """Insert split fee components into the fees table."""
    fee_rows = []
    for year, cat, comp, amt, unit_name in FEE_COMPONENTS:
        unit_id = unit_ids[unit_name]
        multiplier = next(x[1] for x in UNIT_DEFINITIONS if x[0] == unit_name)
        fee_rows.append(
            (
                cat_ids[cat],
                year,
                comp,
                amt,
                unit_id,
                amt * multiplier,
            )
        )

    cur.executemany(
        """
        INSERT OR IGNORE INTO fees (
            category_id, year, component, amount_raw, unit_id, amount_million
        ) VALUES (?, ?, ?, ?, ?, ?);
        """,
        fee_rows,
    )


# ---------------------------------------------------------------------------
# Public API – main entry point
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: str) -> None:
    """Recreate an SQLite database with the more complex schema."""
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    unit_ids = _populate_units(cur)
    cat_ids = _populate_categories(cur)
    _populate_fee_components(cur, unit_ids, cat_ids)

    # Optional: insert some noise expenses
    cur.executemany(
        "INSERT INTO expenses (year, amount, description) VALUES (?, ?, ?);",
        [
            (2016, 12.3, "Office supplies"),
            (2016, 7.8, "Travel"),
            (2015, 10.1, "Legal services"),
            (2014, 4.2, "IT upgrades"),
        ],
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic SQLite finance database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
