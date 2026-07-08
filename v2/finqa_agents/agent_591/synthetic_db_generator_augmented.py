import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""Synthetic DB (augmented) generator.
This script produces a more elaborate schema than the basic version in
`synthetic_db_generator.py`.  The information required to answer the target
question is still present, but now spread across several tables so that an
agent must follow a longer reasoning path.
"""

# ---------------------------------------------------------------------------
# Raw data used to seed the database
# ---------------------------------------------------------------------------

# (country, region)
_LOCATION_ROWS: List[Tuple[str, str]] = [
    ("united kingdom", "europe"),
    ("china", "asia"),
    ("chile", "south america"),
    ("bulgaria", "europe"),
    ("france", "europe"),
    ("scotland", "europe"),
    ("turkey", "asia"),
    # decoy locations
    ("germany", "europe"),
    ("united states", "north america"),
]

# Each project tuple: (name, country, fuel, commissioning_year)
_PROJECT_ROWS: List[Tuple[str, str, str, int]] = [
    ("ballylumford", "united kingdom", "gas", 2010),
    ("jhrh (1)", "china", "hydro", 2010),
    ("nueva ventanas", "chile", "coal", 2010),
    ("st . nikola", "bulgaria", "wind", 2010),
    ("guacolda 4 (2)", "chile", "coal", 2010),
    ("dong qi (3)", "china", "wind", 2010),
    ("huanghua ii (3)", "china", "wind", 2010),
    ("st . patrick", "france", "wind", 2010),
    ("north rhins", "scotland", "wind", 2010),
    ("kepezkaya", "turkey", "hydro", 2010),
    ("damlapinar (4)", "turkey", "hydro", 2010),
    # Some extra projects to add noise / complexity
    ("megawind", "germany", "wind", 2011),
    ("solarone", "united states", "solar", 2010),  # planned, not acquired
]

# (project_name, capacity_mw, record_year)
_CAPACITY_ROWS: List[Tuple[str, int, int]] = [
    ("ballylumford", 1246, 2010),
    ("jhrh (1)", 379, 2010),
    ("nueva ventanas", 272, 2010),
    ("st . nikola", 156, 2010),
    ("guacolda 4 (2)", 152, 2010),
    ("dong qi (3)", 49, 2010),
    ("huanghua ii (3)", 49, 2010),
    ("st . patrick", 35, 2010),
    ("north rhins", 22, 2010),
    ("kepezkaya", 28, 2010),
    ("damlapinar (4)", 16, 2010),
    # extra / decoy capacities
    ("megawind", 300, 2011),
    ("solarone", 50, 2010),
]

# (project_name, event_type, event_year)
_EVENT_ROWS: List[Tuple[str, str, int]] = [
    # Core events we care about
    ("ballylumford", "acquired", 2010),
    ("jhrh (1)", "acquired", 2010),
    ("nueva ventanas", "acquired", 2010),
    ("st . nikola", "commenced", 2010),
    ("guacolda 4 (2)", "commenced", 2010),
    ("dong qi (3)", "commenced", 2010),
    ("huanghua ii (3)", "commenced", 2010),
    ("st . patrick", "commenced", 2010),
    ("north rhins", "commenced", 2010),
    ("kepezkaya", "acquired", 2010),
    ("damlapinar (4)", "acquired", 2010),
    # decoys
    ("megawind", "acquired", 2011),
    ("solarone", "planned", 2010),  # Should be ignored by queries that look for acquired/commenced
]


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _dict_by_key(rows: List[Tuple], key_idx: int = 0):
    """Utility that converts a list of tuples into a dict keyed by a column."""
    return {row[key_idx]: row for row in rows}


def _ensure_foreign_key(conn: sqlite3.Connection):
    conn.execute("PRAGMA foreign_keys = ON")


# ---------------------------------------------------------------------------
# Main DB creation logic
# ---------------------------------------------------------------------------

def create_augmented_db(db_path: Path):
    # Remove existing DB if present for idempotency during local tests
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    _ensure_foreign_key(conn)

    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Schema definition
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS project_events;
        DROP TABLE IF EXISTS capacities;
        DROP TABLE IF EXISTS projects;
        DROP TABLE IF EXISTS locations;

        CREATE TABLE locations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country TEXT NOT NULL,
            region TEXT NOT NULL
        );

        CREATE TABLE projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            location_id INTEGER NOT NULL,
            fuel TEXT NOT NULL,
            commissioning_year INTEGER,
            FOREIGN KEY (location_id) REFERENCES locations(id)
        );

        CREATE TABLE capacities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            capacity_mw INTEGER NOT NULL,
            record_year INTEGER NOT NULL,
            FOREIGN KEY (project_id) REFERENCES projects(id)
        );

        CREATE TABLE project_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            event_type TEXT NOT NULL,   -- e.g. acquired, commenced, planned
            event_year INTEGER NOT NULL,
            FOREIGN KEY (project_id) REFERENCES projects(id)
        );
        """
    )

    # ---------------------------------------------------------------------
    # Populate locations
    # ---------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO locations (country, region) VALUES (?, ?)",
        _LOCATION_ROWS,
    )

    # Map country -> location_id for FK reference
    cur.execute("SELECT id, country FROM locations")
    country_id_map = {country: loc_id for loc_id, country in cur.fetchall()}

    # ---------------------------------------------------------------------
    # Populate projects
    # ---------------------------------------------------------------------
    project_id_map = {}
    project_insert_rows = []
    for name, country, fuel, comm_year in _PROJECT_ROWS:
        loc_id = country_id_map[country]
        project_insert_rows.append((name, loc_id, fuel, comm_year))
    cur.executemany(
        "INSERT INTO projects (name, location_id, fuel, commissioning_year) VALUES (?, ?, ?, ?)",
        project_insert_rows,
    )
    # Build project_id_map
    cur.execute("SELECT id, name FROM projects")
    project_id_map = {name: pid for pid, name in cur.fetchall()}

    # ---------------------------------------------------------------------
    # Populate capacities
    # ---------------------------------------------------------------------
    capacity_insert_rows = [
        (project_id_map[pname], cap, yr) for pname, cap, yr in _CAPACITY_ROWS
    ]
    cur.executemany(
        "INSERT INTO capacities (project_id, capacity_mw, record_year) VALUES (?, ?, ?)",
        capacity_insert_rows,
    )

    # ---------------------------------------------------------------------
    # Populate events
    # ---------------------------------------------------------------------
    event_insert_rows = [
        (project_id_map[pname], evt_type, yr) for pname, evt_type, yr in _EVENT_ROWS
    ]
    cur.executemany(
        "INSERT INTO project_events (project_id, event_type, event_year) VALUES (?, ?, ?)",
        event_insert_rows,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entrypoint
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_augmented_db(db_path)
    print(f"Augmented synthetic DB created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
