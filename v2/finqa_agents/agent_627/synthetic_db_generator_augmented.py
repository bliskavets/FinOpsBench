import argparse
import sqlite3
import os
from pathlib import Path
from typing import List, Tuple
import random

###############################################################################
#  Augmented Synthetic Finance DB Generator                                   #
# ----------------------------------------------------------------------------#
# This generator builds an intentionally richer / more distracting schema      #
# compared with the minimal database.                                          #
#                                                                              #
#   TABLES                                                                     #
#   -------                                                                    #
#   locations          (id, country, region)                                   #
#   fuels              (id, fuel_type)                                         #
#   projects           (id, project_name, location_id, fuel_id)                #
#   capacity_events    (id, project_id, year, event_type, capacity_mw)         #
#                                                                              #
# Only those `capacity_events` that have                                        #
#       year = 2010 and event_type IN ("acquired", "commercial_ops")          #
# are relevant to the ultimate question.                                       #
###############################################################################

# ---------------------------------------------------------------------------
# Core (relevant) projects — exactly the ones referenced in the scenario
# ---------------------------------------------------------------------------
CORE_PROJECTS: List[Tuple[str, str, str, int]] = [
    ("ballylumford", "united kingdom", "gas", 1246),
    ("jhrh (1)", "china", "hydro", 379),
    ("nueva ventanas", "chile", "coal", 272),
    ("st . nikola", "bulgaria", "wind", 156),
    ("guacolda 4 (2)", "chile", "coal", 152),
    ("dong qi (3)", "china", "wind", 49),
    ("huanghua ii (3)", "china", "wind", 49),
    ("st . patrick", "france", "wind", 35),
    ("north rhins", "scotland", "wind", 22),
    ("kepezkaya", "turkey", "hydro", 28),
    ("damlapinar (4)", "turkey", "hydro", 16),
]

# Distractor projects that should NOT influence the answer
DISTRACTOR_PROJECTS: List[Tuple[str, str, str, int]] = [
    ("alpha solar", "spain", "solar", 100),
    ("beta biomass", "usa", "biomass", 75),
    ("gamma gas peaker", "canada", "gas", 150),
]

ACQUIRED_OPS_EVENT_TYPES = ["acquired", "commercial_ops"]
OTHER_EVENT_TYPES = ["maintenance", "refinanced", "upgraded"]

###############################################################################
#                            Helper functions                                  #
###############################################################################

def create_schema(cur: sqlite3.Cursor) -> None:
    """Create all tables, dropping any prior versions for idempotency."""
    cur.executescript(
        """
        DROP TABLE IF EXISTS capacity_events;
        DROP TABLE IF EXISTS projects;
        DROP TABLE IF EXISTS locations;
        DROP TABLE IF EXISTS fuels;

        CREATE TABLE locations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country TEXT NOT NULL,
            region TEXT
        );

        CREATE TABLE fuels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fuel_type TEXT NOT NULL
        );

        CREATE TABLE projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_name TEXT NOT NULL,
            location_id INTEGER NOT NULL,
            fuel_id INTEGER NOT NULL,
            FOREIGN KEY(location_id) REFERENCES locations(id),
            FOREIGN KEY(fuel_id)  REFERENCES fuels(id)
        );

        CREATE TABLE capacity_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            event_type TEXT NOT NULL,
            capacity_mw INTEGER NOT NULL,
            FOREIGN KEY(project_id) REFERENCES projects(id)
        );
        """
    )


def _get_or_insert(cur: sqlite3.Cursor, table: str, column: str, value: str) -> int:
    """Return row id for `value` in `table.column`, inserting it if necessary."""
    value_lc = value.lower()
    cur.execute(f"SELECT id FROM {table} WHERE {column} = ?", (value_lc,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute(f"INSERT INTO {table} ({column}) VALUES (?)", (value_lc,))
    return cur.lastrowid


def populate_tables(cur: sqlite3.Cursor) -> None:
    """Populate tables with both core and distractor data."""
    all_projects = CORE_PROJECTS + DISTRACTOR_PROJECTS
    project_id_map = {}

    # 1️⃣  Insert into `projects` (plus helper tables locations / fuels)
    for project_name, country, fuel_type, _mw in all_projects:
        loc_id = _get_or_insert(cur, "locations", "country", country)
        fuel_id = _get_or_insert(cur, "fuels", "fuel_type", fuel_type)
        cur.execute(
            "INSERT INTO projects (project_name, location_id, fuel_id) VALUES (?,?,?)",
            (project_name.lower(), loc_id, fuel_id),
        )
        project_id_map[project_name] = cur.lastrowid

    # 2️⃣  Relevant 2010 capacity events for CORE_PROJECTS
    for idx, (project_name, _country, _fuel, mw) in enumerate(CORE_PROJECTS):
        event_type = ACQUIRED_OPS_EVENT_TYPES[idx % 2]  # alternate for some variety
        cur.execute(
            "INSERT INTO capacity_events (project_id, year, event_type, capacity_mw) VALUES (?,?,?,?)",
            (project_id_map[project_name], 2010, event_type, mw),
        )

    # 3️⃣  Irrelevant events (different years/types) for CORE_PROJECTS
    for project_name, _country, _fuel, mw in CORE_PROJECTS:
        for yr in (2008, 2009, 2011, 2012):
            ev_type = random.choice(ACQUIRED_OPS_EVENT_TYPES + OTHER_EVENT_TYPES)
            cur.execute(
                "INSERT INTO capacity_events (project_id, year, event_type, capacity_mw) VALUES (?,?,?,?)",
                (project_id_map[project_name], yr, ev_type, int(mw * 0.1)),
            )

    # 4️⃣  Events for DISTRACTOR_PROJECTS
    for project_name, _country, _fuel, mw in DISTRACTOR_PROJECTS:
        # 2010 event but wrong event_type → should be filtered out
        cur.execute(
            "INSERT INTO capacity_events (project_id, year, event_type, capacity_mw) VALUES (?,?,?,?)",
            (project_id_map[project_name], 2010, "maintenance", mw),
        )
        # Valid event_type but wrong year → should be filtered out
        cur.execute(
            "INSERT INTO capacity_events (project_id, year, event_type, capacity_mw) VALUES (?,?,?,?)",
            (project_id_map[project_name], 2011, "acquired", mw),
        )

###############################################################################
#                             Entry-point                                      #
###############################################################################

def create_database(db_path: str) -> None:
    """Create and populate the augmented sqlite database."""
    # Ensure parent directory exists
    db_dir = os.path.dirname(db_path) or "."
    Path(db_dir).mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        create_schema(cur)
        populate_tables(cur)
        conn.commit()
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with distractors.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB file to generate")
    args = parser.parse_args()

    create_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
