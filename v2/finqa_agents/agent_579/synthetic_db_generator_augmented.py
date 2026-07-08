import argparse
import os
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* database introduces a richer, more realistic schema than the
minimal one used in the first phase.  The goal is to add indirection and
potential distractors while still keeping the correct answer discoverable via
an appropriate tool-calling plan.

Schema (ER-style)
=================
assets
    ├─ asset_id           INTEGER  PK
    ├─ asset_name         TEXT
    ├─ asset_category     TEXT      (e.g. "mining", "upgrader", "pipeline")

locations
    ├─ location_id        INTEGER  PK
    ├─ asset_id           INTEGER  FK → assets(asset_id)
    ├─ region             TEXT      (e.g. "Fort McMurray")
    ├─ province_state     TEXT      (e.g. "Alberta")
    ├─ country            TEXT

ownerships
    ├─ ownership_id       INTEGER  PK
    ├─ asset_id           INTEGER  FK → assets(asset_id)
    ├─ company_name       TEXT      (e.g. "Our Corporation")
    ├─ ownership_role     TEXT      (e.g. "operator", "non-operator")
    ├─ interest_pct       INTEGER   (whole-number %)

Rationale for extra complexity
------------------------------
1.  The **percentage** the question asks about now resides *two hops away* from
    the asset name: `assets` → `ownerships` (percentage) and optionally
    `locations` (for geographical disambiguation).
2.  Several *distractor* assets with overlapping keywords and mixed ownership
    stakes are added so that naïve keyword matching is insufficient.
3.  Assets can have **multiple owners**; the correct percentage must be taken
    for the company named "Our Corporation".
4.  The script is completely deterministic, ensuring repeatable results.
"""

# ---------------------------------------------------------------------------
# Data definitions (deterministic, hard-coded for reproducibility)
# ---------------------------------------------------------------------------

ASSETS: List[Tuple[str, str]] = [
    # (asset_name, asset_category)
    (
        "AOSP mining and extraction assets (Muskeg River & Jackpine)",
        "mining",
    ),
    ("AOSP Scotford upgrader", "upgrader"),
    ("Athabasca North exploration blocks", "exploration"),
    ("Sunrise SAGD facility", "thermal"),
    ("Kearl mining complex", "mining"),
    ("Cold Lake heavy-oil assets", "thermal"),
    ("AOSP Corridor pipeline", "pipeline"),
    ("Surmont SAGD Project", "thermal"),
    ("Jackfish in-situ project", "thermal"),
    ("Horizon oil sands project", "mining"),
]

# asset_name must be unique in this list; its ordinal position → asset_id when
# inserted sequentially (AUTOINCREMENT).

LOCATIONS: List[Tuple[int, str, str, str]] = [
    # (asset_index (0-based), region, province_state, country)
    (0, "Fort McMurray", "Alberta", "Canada"),
    (1, "Fort Saskatchewan", "Alberta", "Canada"),
    (2, "Athabasca Area", "Alberta", "Canada"),
    (3, "Peace River", "Alberta", "Canada"),
    (4, "Kearl Lake", "Alberta", "Canada"),
    (5, "Cold Lake", "Alberta", "Canada"),
    (6, "Athabasca Corridor", "Alberta", "Canada"),
    (7, "Surmont", "Alberta", "Canada"),
    (8, "Conklin", "Alberta", "Canada"),
    (9, "Fort McMurray", "Alberta", "Canada"),
]

OWNERSHIPS: List[Tuple[int, str, str, int]] = [
    # (asset_index (0-based), company_name, ownership_role, interest_pct)
    (0, "Our Corporation", "non-operator", 20),  # ← **the fact we need**
    (0, "Mega Energy Inc.", "operator", 60),
    (0, "Another Partner", "non-operator", 20),

    (1, "Our Corporation", "non-operator", 10),
    (1, "Mega Energy Inc.", "operator", 70),
    (1, "SynFuel Ltd.", "non-operator", 20),

    (2, "Exploration Co.", "operator", 50),
    (2, "Our Corporation", "non-operator", 35),
    (2, "Tiny Stake LLC", "non-operator", 15),

    # Other assets without any ownership by Our Corporation – pure distractors
    (3, "Thermal Partners", "operator", 75),
    (3, "BitOil Pvt", "non-operator", 25),

    (4, "Imperial Oil", "operator", 70),
    (4, "NorthEnergy", "non-operator", 30),

    (5, "HeavyOil Ltd.", "operator", 60),
    (5, "Thermal Partners", "non-operator", 40),

    (6, "Pipeline Co.", "operator", 100),

    (7, "CNRL", "operator", 60),
    (7, "Our Corporation", "non-operator", 40),  # another stake by us (40%)

    (8, "Cenovus", "operator", 100),

    (9, "SynOil", "operator", 100),
]

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE assets (
            asset_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_name     TEXT NOT NULL UNIQUE,
            asset_category TEXT
        );

        CREATE TABLE locations (
            location_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_id        INTEGER NOT NULL,
            region          TEXT,
            province_state  TEXT,
            country         TEXT,
            FOREIGN KEY(asset_id) REFERENCES assets(asset_id)
        );

        CREATE TABLE ownerships (
            ownership_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_id       INTEGER NOT NULL,
            company_name   TEXT NOT NULL,
            ownership_role TEXT,
            interest_pct   INTEGER NOT NULL,
            FOREIGN KEY(asset_id) REFERENCES assets(asset_id)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert into assets
    for asset_name, category in ASSETS:
        cur.execute(
            "INSERT INTO assets (asset_name, asset_category) VALUES (?, ?);",
            (asset_name, category),
        )

    # Retrieve generated asset_ids mapping (by insertion order)
    cur.execute("SELECT asset_id, asset_name FROM assets;")
    rows = cur.fetchall()
    name_to_id = {name: aid for aid, name in rows}

    # Insert into locations
    for asset_idx, region, prov, country in LOCATIONS:
        asset_name = ASSETS[asset_idx][0]
        aid = name_to_id[asset_name]
        cur.execute(
            """
            INSERT INTO locations (asset_id, region, province_state, country)
            VALUES (?, ?, ?, ?);
            """,
            (aid, region, prov, country),
        )

    # Insert into ownerships
    for asset_idx, company, role, pct in OWNERSHIPS:
        aid = name_to_id[ASSETS[asset_idx][0]]
        cur.execute(
            """
            INSERT INTO ownerships (asset_id, company_name, ownership_role, interest_pct)
            VALUES (?, ?, ?, ?);
            """,
            (aid, company, role, pct),
        )

    conn.commit()


def build_database(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to save the SQLite database",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
