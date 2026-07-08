import sqlite3
import argparse
import os
from random import randint, choice, seed

"""
synthetic_db_generator_augmented.py

Creates a richer, more "real-world looking" SQLite database than the
minimal one used in the first part of the environment.  The schema is
split into several tables so that answering the question requires the
agent to move through multiple layers of abstraction.

Schema (only the parts required for the task are documented):

1. cruise_lines
       id               INTEGER PK
       name             TEXT UNIQUE
       headquarters     TEXT
       year_founded     INTEGER

2. ships
       id               INTEGER PK
       cruise_line_id   INTEGER  – FK → cruise_lines.id
       name             TEXT UNIQUE
       build_year       INTEGER

3. ship_specs           – key/value pairs per ship (EAV-style)
       id               INTEGER PK
       ship_id          INTEGER  – FK → ships.id
       spec_key         TEXT      (e.g. "berth_capacity", "gross_tonnage")
       spec_value       TEXT      (stored as text to allow heterogenous values)

4. routes               – **distractor** table, never used for the answer
       id, ship_id, region, season

Only two rows in ship_specs (with spec_key == 'berth_capacity') are
relevant to compute the correct answer; everything else is noise to make
reasoning harder.
"""


# ------------------------- helper functions ---------------------------------

def _exec_script(cur: sqlite3.Cursor, script: str):
    """Execute a multi-statement SQL script (DDL/insert) safely."""
    cur.executescript(script)


# ------------------------- data generation ----------------------------------

def build_database(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # -------------------------------------------------------------------
    # DDL – create tables
    # -------------------------------------------------------------------
    _exec_script(
        cur,
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE cruise_lines (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT UNIQUE,
            headquarters  TEXT,
            year_founded  INTEGER
        );

        CREATE TABLE ships (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            cruise_line_id  INTEGER,
            name            TEXT UNIQUE,
            build_year      INTEGER,
            FOREIGN KEY (cruise_line_id) REFERENCES cruise_lines(id)
        );

        CREATE TABLE ship_specs (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            ship_id    INTEGER,
            spec_key   TEXT,
            spec_value TEXT,
            FOREIGN KEY (ship_id) REFERENCES ships(id)
        );

        CREATE TABLE routes (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            ship_id   INTEGER,
            region    TEXT,
            season    TEXT,
            FOREIGN KEY (ship_id) REFERENCES ships(id)
        );
        """,
    )

    # -------------------------------------------------------------------
    # Insert cruise lines – include a bunch of distractors
    # -------------------------------------------------------------------
    cruise_lines = [
        ("TUI Cruises", "Hamburg", 2008),  # the one we care about
        ("Royal Caribbean International", "Miami", 1968),
        ("Carnival Cruise Line", "Miami", 1972),
        ("MSC Cruises", "Geneva", 1989),
        ("Norwegian Cruise Line", "Miami", 1966),
    ]
    cur.executemany(
        "INSERT INTO cruise_lines (name, headquarters, year_founded) VALUES (?, ?, ?)",
        cruise_lines,
    )

    # Map name → id for FK insertion
    cur.execute("SELECT id, name FROM cruise_lines")
    id_map = {name: cid for cid, name in cur.fetchall()}

    # -------------------------------------------------------------------
    # Insert ships
    # -------------------------------------------------------------------
    ships = [
        # TUI Cruises ships (relevant)
        (id_map["TUI Cruises"], "Mein Schiff 1", 1996),
        (id_map["TUI Cruises"], "Mein Schiff 2", 1997),
        # Other ships as noise
        (id_map["Royal Caribbean International"], "Harmony of the Seas", 2016),
        (id_map["Royal Caribbean International"], "Wonder of the Seas", 2022),
        (id_map["Carnival Cruise Line"], "Carnival Vista", 2016),
        (id_map["MSC Cruises"], "MSC Seaside", 2017),
    ]
    cur.executemany(
        "INSERT INTO ships (cruise_line_id, name, build_year) VALUES (?, ?, ?)",
        ships,
    )

    # Build helper: ship name → id
    cur.execute("SELECT id, name FROM ships")
    ship_id_map = {name: sid for sid, name in cur.fetchall()}

    # -------------------------------------------------------------------
    # Insert ship_specs – we care about 'berth_capacity'. Everything else
    # is flavour text to make the DB look realistic.
    # -------------------------------------------------------------------
    seed(42)  # deterministic distractor numbers

    specs_to_insert = []

    # Relevant rows
    specs_to_insert.extend(
        [
            (ship_id_map["Mein Schiff 1"], "berth_capacity", "1900"),
            (ship_id_map["Mein Schiff 2"], "berth_capacity", "1900"),
        ]
    )

    # Add lots of irrelevant specs for the same ships
    for ship in ["Mein Schiff 1", "Mein Schiff 2"]:
        sid = ship_id_map[ship]
        specs_to_insert.extend(
            [
                (sid, "gross_tonnage", str(randint(70_000, 80_000))),
                (sid, "crew_capacity", str(randint(700, 900))),
                (sid, "max_speed_knots", str(randint(19, 22))),
            ]
        )

    # Add specs for the distractor ships, including misleading capacities
    # that differ from berth numbers.
    for ship in [
        "Harmony of the Seas",
        "Wonder of the Seas",
        "Carnival Vista",
        "MSC Seaside",
    ]:
        sid = ship_id_map[ship]
        specs_to_insert.extend(
            [
                (sid, "berth_capacity", str(randint(4000, 6900))),
                (sid, "gross_tonnage", str(randint(100_000, 230_000))),
                (sid, "crew_capacity", str(randint(1200, 2200))),
            ]
        )

    cur.executemany(
        "INSERT INTO ship_specs (ship_id, spec_key, spec_value) VALUES (?, ?, ?)",
        specs_to_insert,
    )

    # -------------------------------------------------------------------
    # Insert routes table with garbage, purely as bait
    # -------------------------------------------------------------------
    seasons = ["Summer", "Winter", "Spring", "Autumn"]
    regions = [
        "Caribbean",
        "Mediterranean",
        "Baltic",
        "Trans-Atlantic",
        "South America",
    ]
    for ship_name in ship_id_map.keys():
        for _ in range(3):
            cur.execute(
                "INSERT INTO routes (ship_id, region, season) VALUES (?, ?, ?)",
                (
                    ship_id_map[ship_name],
                    choice(regions),
                    choice(seasons),
                ),
            )

    conn.commit()
    conn.close()


# ------------------------- CLI entry-point ----------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
