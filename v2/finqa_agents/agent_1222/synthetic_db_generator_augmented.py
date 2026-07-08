"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a *richer* SQLite database modelling multiple real-estate acquisitions
with a relational schema split across several tables.  The structure forces an
agent to traverse multiple hops (acquisitions ➜ allocations ➜ categories) in
order to obtain the figures required to answer the question:

    "Of the December 2007 property purchase what was the percent of assets
     allocated to in-service real estate assets?"

The original minimal database stored allocation figures directly on the
`acquisitions` table.  The augmented version separates concerns into dedicated
`locations`, `categories`, and `allocations` tables and injects additional
irrelevant acquisitions to increase distractors.

Schema:
    locations (
        id          INTEGER PRIMARY KEY,
        city        TEXT,
        state       TEXT,
        country     TEXT
    )

    acquisitions (
        id               INTEGER PRIMARY KEY,
        purchase_date    TEXT,         -- ISO: YYYY-MM-DD
        description      TEXT,
        total_price_million REAL,
        location_id      INTEGER,
        FOREIGN KEY(location_id) REFERENCES locations(id)
    )

    categories (
        id    INTEGER PRIMARY KEY,
        name  TEXT UNIQUE              -- e.g. "In-Service Real Estate Assets"
    )

    allocations (
        id             INTEGER PRIMARY KEY,
        acquisition_id INTEGER,
        category_id    INTEGER,
        amount_million REAL,
        FOREIGN KEY(acquisition_id) REFERENCES acquisitions(id),
        FOREIGN KEY(category_id)    REFERENCES categories(id)
    )

The *relevant* acquisition (five industrial buildings in Seattle/Virginia/
Houston on 2007-12-13) is present but surrounded by several other transactions
—including two other December 2007 deals—to raise ambiguity.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path
from typing import Dict, Tuple, List

DB_FILE_DEFAULT = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper builders
# ---------------------------------------------------------------------------

def exec_script(cur: sqlite3.Cursor, script: str):
    """Execute a multi-statement SQL script (helper for schema creation)."""
    cur.executescript(script)


def build_schema(cur: sqlite3.Cursor):
    exec_script(
        cur,
        """
        DROP TABLE IF EXISTS allocations;
        DROP TABLE IF EXISTS acquisitions;
        DROP TABLE IF EXISTS locations;
        DROP TABLE IF EXISTS categories;

        CREATE TABLE locations (
            id       INTEGER PRIMARY KEY,
            city     TEXT,
            state    TEXT,
            country  TEXT
        );

        CREATE TABLE acquisitions (
            id                    INTEGER PRIMARY KEY,
            purchase_date         TEXT,
            description           TEXT,
            total_price_million   REAL,
            location_id           INTEGER,
            FOREIGN KEY(location_id) REFERENCES locations(id)
        );

        CREATE TABLE categories (
            id    INTEGER PRIMARY KEY,
            name  TEXT UNIQUE
        );

        CREATE TABLE allocations (
            id             INTEGER PRIMARY KEY,
            acquisition_id INTEGER,
            category_id    INTEGER,
            amount_million REAL,
            FOREIGN KEY(acquisition_id) REFERENCES acquisitions(id),
            FOREIGN KEY(category_id)    REFERENCES categories(id)
        );
        """,
    )


def seed_categories(cur: sqlite3.Cursor) -> Dict[str, int]:
    names = [
        "In-Service Real Estate Assets",
        "Undeveloped Land",
        "Lease Related Intangible Assets",
        "Working Capital Related Assets & Liabilities",
        "Other Assets",
    ]
    cur.executemany("INSERT INTO categories(name) VALUES (?);", [(n,) for n in names])
    cur.execute("SELECT id, name FROM categories;")
    return {name: cid for cid, name in cur.fetchall()}


def get_or_create_location(cur: sqlite3.Cursor, city: str, state: str, country: str = "USA") -> int:
    cur.execute(
        "SELECT id FROM locations WHERE city = ? AND state = ? AND country = ?;",
        (city, state, country),
    )
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute(
        "INSERT INTO locations(city, state, country) VALUES(?,?,?);",
        (city, state, country),
    )
    return cur.lastrowid


def add_acquisition(
    cur: sqlite3.Cursor,
    acq_id: int,
    date: str,
    description: str,
    total_price: float,
    location: Tuple[str, str, str],  # (city, state, country)
    allocations: Dict[str, float],
    category_ids: Dict[str, int],
):
    loc_id = get_or_create_location(cur, *location)
    cur.execute(
        """
        INSERT INTO acquisitions(id, purchase_date, description, total_price_million, location_id)
        VALUES(?,?,?,?,?);
        """,
        (acq_id, date, description, total_price, loc_id),
    )

    # Ensure working-capital allocation is auto-computed if not provided
    specified_sum = sum(allocations.values())
    if round(specified_sum, 2) < round(total_price, 2):
        remainder = round(total_price - specified_sum, 2)
        allocations.setdefault(
            "Working Capital Related Assets & Liabilities", remainder
        )

    for cat_name, amt in allocations.items():
        cat_id = category_ids[cat_name]
        cur.execute(
            "INSERT INTO allocations(acquisition_id, category_id, amount_million) VALUES(?,?,?);",
            (acq_id, cat_id, amt),
        )


# ---------------------------------------------------------------------------
# Data population
# ---------------------------------------------------------------------------

def populate_data(cur: sqlite3.Cursor, category_ids: Dict[str, int]):
    """Insert the *relevant* acquisition plus a handful of decoys."""

    # 1) THE RELEVANT TRANSACTION -------------------------------------------------
    add_acquisition(
        cur,
        acq_id=103,
        date="2007-12-13",
        description="Purchase of five industrial buildings in Seattle, Virginia and Houston",
        total_price=89.7,
        location=("Houston", "TX", "USA"),  # primary reporting hub
        allocations={
            "In-Service Real Estate Assets": 64.1,
            "Undeveloped Land": 20.0,
            "Lease Related Intangible Assets": 5.4,
        },
        category_ids=category_ids,
    )

    # 2) DISTRACTOR DECEMBER 2007 TRANSACTION -------------------------------------
    add_acquisition(
        cur,
        acq_id=104,
        date="2007-12-18",
        description="Acquisition of three distribution warehouses in Dallas metro",
        total_price=72.3,
        location=("Dallas", "TX", "USA"),
        allocations={
            "In-Service Real Estate Assets": 30.0,
            "Undeveloped Land": 35.0,
            "Lease Related Intangible Assets": 5.0,
        },
        category_ids=category_ids,
    )

    # 3) EARLIER 2007 TRANSACTION --------------------------------------------------
    add_acquisition(
        cur,
        acq_id=101,
        date="2007-02-15",
        description="Acquisition of a downtown Chicago office tower",
        total_price=150.0,
        location=("Chicago", "IL", "USA"),
        allocations={
            "In-Service Real Estate Assets": 125.0,
            "Lease Related Intangible Assets": 10.0,
            # working-capital will auto-fill
        },
        category_ids=category_ids,
    )

    # 4) POST-2007 DISTRACTORS -----------------------------------------------------
    extra_data: List[Tuple[int, str, str, float, Tuple[str, str, str], Dict[str, float]]] = [
        (
            105,
            "2008-03-22",
            "Purchase of logistics hub in Atlanta",
            98.5,
            ("Atlanta", "GA", "USA"),
            {"In-Service Real Estate Assets": 60.0, "Other Assets": 20.0},
        ),
        (
            106,
            "2009-07-30",
            "Acquisition of mixed-use development in Denver",
            210.4,
            ("Denver", "CO", "USA"),
            {
                "Undeveloped Land": 80.0,
                "In-Service Real Estate Assets": 90.0,
                "Lease Related Intangible Assets": 15.0,
            },
        ),
        (
            107,
            "2008-12-05",
            "Portfolio of suburban offices in Tampa",
            120.0,
            ("Tampa", "FL", "USA"),
            {"In-Service Real Estate Assets": 95.0, "Lease Related Intangible Assets": 7.0},
        ),
    ]

    for acq_id, date, desc, total, loc, alloc_dict in extra_data:
        add_acquisition(
            cur,
            acq_id=acq_id,
            date=date,
            description=desc,
            total_price=total,
            location=loc,
            allocations=alloc_dict,
            category_ids=category_ids,
        )


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def build_database(db_path: Path | str = DB_FILE_DEFAULT):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    build_schema(cur)
    cat_ids = seed_categories(cur)
    populate_data(cur, cat_ids)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate *augmented* synthetic finance DB with distractors.",
    )
    parser.add_argument(
        "--output",
        default=DB_FILE_DEFAULT,
        help="Path where the SQLite database should be written.",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
