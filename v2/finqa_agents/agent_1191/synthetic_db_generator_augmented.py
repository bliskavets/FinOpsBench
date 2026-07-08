import argparse
import sqlite3
import os
import random

"""
Augmented Synthetic Finance DB Generator
---------------------------------------
This script builds a substantially richer SQLite database than the original
`synthetic_db_generator.py`.  The intent is to keep the data **required** to
answer the question exactly the same while surrounding it with plausible but
irrelevant noise so that tool-using agents have to reason through a slightly
more complex schema.

Schema Overview
===============
1. segments
   id   INTEGER  PK
   name TEXT     UNIQUE

2. assets
   id         INTEGER  PK
   name       TEXT     UNIQUE  -- e.g., "Deepwater"
   segment_id INTEGER  FK -> segments(id)

3. impairments
   id              INTEGER PK
   asset_id        INTEGER FK -> assets(id)
   impairment_type TEXT               -- e.g., "Asset", "Goodwill", etc.
   amount_musd     REAL               -- stored in *millions* of USD
   fiscal_year     INTEGER            -- 4-digit year

Design Decisions
================
•  The four rows relevant to the question (Deepwater 2010, etc.) are inserted
   **exactly** as in the minimal DB so that the correct percentage (79 / 389 ≈
   19.5%) is preserved.
•  Additional segments, assets and impairment records are generated for other
   fiscal years (2008-2014) to create distractors.
•  No extra impairments are inserted for fiscal_year == 2010 so that the total
   for 2010 remains 389.
•  Random amounts are generated in a *deterministic* fashion (random.seed(42))
   so that the DB is reproducible.

Running
=======
python synthetic_db_generator_augmented.py --output synthetic_finance.db
"""

SEGMENTS = [
    "North America Generation",
    "Asia Generation",
    "EMEA Generation",
    "South America Generation",
]

# Core assets needed for the answer
CORE_ASSETS = [
    ("Southland (Huntington Beach)", "North America Generation"),
    ("Tisza II", "EMEA Generation"),
    ("Deepwater", "North America Generation"),
    ("Other (Misc)", "Corporate/Other"),  # create a synthetic segment for this
]

# Extra (distractor) assets
EXTRA_ASSETS = [
    ("Kelanitissa", "Asia Generation"),
    ("RedHawk", "North America Generation"),
    ("La Cebia", "South America Generation"),
    ("WindGale", "EMEA Generation"),
]

# Impairment types
IMPAIRMENT_TYPES = ["Asset", "Goodwill", "Intangibles", "Inventory"]


def setup_schema(cur):
    """Create the required tables (drops them first if they exist)."""
    cur.executescript(
        """
        DROP TABLE IF EXISTS impairments;
        DROP TABLE IF EXISTS assets;
        DROP TABLE IF EXISTS segments;
        
        CREATE TABLE segments (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE assets (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT UNIQUE NOT NULL,
            segment_id INTEGER,
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        );

        CREATE TABLE impairments (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_id        INTEGER NOT NULL,
            impairment_type TEXT NOT NULL,
            amount_musd     REAL NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            FOREIGN KEY (asset_id) REFERENCES assets(id)
        );
        """
    )


def insert_segments(cur):
    """Insert unique segment names and return a mapping name -> id."""
    # Ensure CORE_ASSETS segments are included even if not in SEGMENTS list
    all_segment_names = set(SEGMENTS)
    for _, seg in CORE_ASSETS:
        all_segment_names.add(seg)
    cur.executemany(
        "INSERT INTO segments (name) VALUES (?)",
        [(s,) for s in sorted(all_segment_names)],
    )
    cur.connection.commit()
    rows = cur.execute("SELECT id, name FROM segments").fetchall()
    return {name: sid for sid, name in rows}


def insert_assets(cur, segment_name_to_id):
    """Insert core & extra assets. Returns mapping asset_name -> asset_id."""
    all_assets = CORE_ASSETS + EXTRA_ASSETS
    asset_rows = []
    for asset_name, seg_name in all_assets:
        seg_id = segment_name_to_id[seg_name]
        asset_rows.append((asset_name, seg_id))
    cur.executemany(
        "INSERT INTO assets (name, segment_id) VALUES (?, ?)", asset_rows
    )
    cur.connection.commit()
    rows = cur.execute("SELECT id, name FROM assets").fetchall()
    return {name: aid for aid, name in rows}


def insert_impairments(cur, asset_name_to_id):
    # 1) Insert the *exact* 2010 impairments required for the question
    core_impairments_2010 = [
        ("Southland (Huntington Beach)", "Asset", 200.0, 2010),
        ("Tisza II", "Asset", 85.0, 2010),
        ("Deepwater", "Asset", 79.0, 2010),
        ("Other (Misc)", "Asset", 25.0, 2010),
    ]

    rows_to_insert = [
        (asset_name_to_id[name], imp_type, amt, year)
        for name, imp_type, amt, year in core_impairments_2010
    ]

    # 2) Generate *noise* impairments for years other than 2010
    random.seed(42)  # make deterministic
    for year in range(2008, 2015):
        if year == 2010:
            continue  # already covered
        for asset_name in asset_name_to_id.keys():
            # Randomly decide whether this asset had an impairment that year
            if random.random() < 0.4:  # 40% chance
                amt = round(random.uniform(5, 250), 2)  # millions
                imp_type = random.choice(IMPAIRMENT_TYPES)
                rows_to_insert.append(
                    (asset_name_to_id[asset_name], imp_type, amt, year)
                )

    cur.executemany(
        "INSERT INTO impairments (asset_id, impairment_type, amount_musd, fiscal_year) VALUES (?,?,?,?)",
        rows_to_insert,
    )
    cur.connection.commit()


def generate_db(db_path: str):
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        setup_schema(cur)
        seg_name_to_id = insert_segments(cur)
        asset_name_to_id = insert_assets(cur, seg_name_to_id)
        insert_impairments(cur, asset_name_to_id)
        conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to generate",
    )
    args = parser.parse_args()
    generate_db(args.output)


if __name__ == "__main__":
    main()
