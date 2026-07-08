import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* database generator builds a richer schema than the minimal
one used in the first part of the environment.  The main goal is to keep the
information necessary to answer the question intact while surrounding it with
additional – potentially distracting – data so that an agent has to reason
carefully and rely on the right abstractions.

Schema (entity-relationship view)
--------------------------------
iso_markets       1 ────────<  plants  >──────── 1   locations
                       |                       
                       |                       
                       v                       
                  reactors  >──────── 1  reactor_types

Extra noise:      regulatory_events (irrelevant to the capacity question)

Key design decisions for difficulty
-----------------------------------
1.  A *status* column is introduced on `plants` ("active" vs "inactive").
    Some boiling-water plants are inactive so that naive tools summing all
    BWRs will over-count.  The *correct* tools will (later) filter to
    active plants only, preserving the expected answer (2131 MW).
2.  Additional reactor types ("advanced boiling water", etc.) are populated
    to create potential confusion between similar nomenclature.
3.  A few extra PWR plants are inserted to enlarge the search space.
4.  `reactors` is a separate table, forcing a join from plants ➜ reactors
    ➜ reactor_types to obtain capacity figures.
"""

# ---------------------------------------------------------------------------
# Static synthetic rows – just enough realism; not randomly generated so that
# the test remains deterministic.
# ---------------------------------------------------------------------------
ISO_MARKETS = [
    ("iso-ne",),  # New England Independent System Operator
    ("nyiso",),   # New York ISO
    ("miso",),    # Midcontinent ISO
    ("spp",),     # Southwest Power Pool – noise
]

LOCATIONS = [
    ("Plymouth", "MA"),  # 1 – Pilgrim
    ("Oswego", "NY"),    # 2 – FitzPatrick
    ("Vernon", "VT"),    # 3 – Vermont Yankee
    ("Buchanan", "NY"),  # 4 – Indian Point (shared)
    ("Covert", "MI"),    # 5 – Palisades
    ("St. Francisville", "LA"),  # 6 – River Bend (noise BWR but inactive)
    ("Port Gibson", "MS"),        # 7 – Grand Gulf (noise ABWR but inactive)
]

REACTOR_TYPES = [
    ("boiling water",),
    ("pressurized water",),
    ("advanced boiling water",),  # noise – similar wording
]

# plants: (plant_name, iso_market_name, location_index, in_service_year, acquired_date, status)
PLANTS = [
    ("pilgrim", "iso-ne", 1, 1972, "1999-07-01", "active"),
    ("fitzpatrick", "nyiso", 2, 1975, "2000-11-01", "active"),
    ("vermont yankee", "iso-ne", 3, 1972, "2002-07-01", "active"),
    ("indian point 3", "nyiso", 4, 1976, "2000-11-01", "active"),
    ("indian point 2", "nyiso", 4, 1974, "2001-09-01", "active"),
    ("palisades", "miso", 5, 1971, "2007-04-01", "active"),
    # Noise / inactive
    ("river bend", "spp", 6, 1986, "2010-01-15", "inactive"),
    ("grand gulf", "miso", 7, 1985, "2008-06-30", "inactive"),
]

# reactors: (plant_name, reactor_type_name, capacity_mw)
REACTORS = [
    ("pilgrim", "boiling water", 688),
    ("fitzpatrick", "boiling water", 838),
    ("vermont yankee", "boiling water", 605),
    ("indian point 3", "pressurized water", 1041),
    ("indian point 2", "pressurized water", 1028),
    ("palisades", "pressurized water", 811),
    # Noise / inactive but same reactor type (trap)
    ("river bend", "boiling water", 974),
    ("grand gulf", "advanced boiling water", 1351),
]

# regulatory_events: purely distracting
REG_EVENTS = [
    ("pilgrim", "NRC placed plant in column 4 for performance issues", "2015-09-02"),
    ("river bend", "Unplanned outage due to weather", "2019-04-19"),
]


# ---------------------------------------------------------------------------
# Helper routines
# ---------------------------------------------------------------------------

def build_augmented_db(db_path: str):
    Path(db_path).unlink(missing_ok=True)  # start fresh each time
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------- schema ----------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE iso_markets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE locations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city TEXT NOT NULL,
            state TEXT NOT NULL
        );

        CREATE TABLE reactor_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type_name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE plants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plant_name TEXT UNIQUE NOT NULL,
            iso_market_id INTEGER,
            location_id INTEGER,
            in_service_year INTEGER,
            acquired_date TEXT,
            status TEXT CHECK(status IN ('active','inactive')) NOT NULL DEFAULT 'active',
            FOREIGN KEY (iso_market_id) REFERENCES iso_markets(id),
            FOREIGN KEY (location_id)  REFERENCES locations(id)
        );

        CREATE TABLE reactors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plant_id INTEGER NOT NULL,
            reactor_type_id INTEGER NOT NULL,
            capacity_mw INTEGER NOT NULL,
            FOREIGN KEY (plant_id) REFERENCES plants(id),
            FOREIGN KEY (reactor_type_id) REFERENCES reactor_types(id)
        );

        CREATE TABLE regulatory_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plant_id INTEGER,
            event_desc TEXT,
            event_date TEXT,
            FOREIGN KEY (plant_id) REFERENCES plants(id)
        );
        """
    )

    # ---------- populate dim tables ----------
    cur.executemany("INSERT INTO iso_markets (name) VALUES (?);", ISO_MARKETS)
    cur.executemany("INSERT INTO locations (city, state) VALUES (?,?);", LOCATIONS)
    cur.executemany("INSERT INTO reactor_types (type_name) VALUES (?);", REACTOR_TYPES)

    # helper maps
    cur.execute("SELECT id, name FROM iso_markets;")
    iso_map = {name: idx for idx, name in cur.fetchall()}
    cur.execute("SELECT id, city, state FROM locations;")
    loc_map = {(city, state): idx for idx, city, state in cur.fetchall()}
    cur.execute("SELECT id, type_name FROM reactor_types;")
    rtype_map = {tname: idx for idx, tname in cur.fetchall()}

    # ---------- insert plants ----------
    for plant_name, iso_name, loc_idx_in_list, year, acquired_date, status in PLANTS:
        # location id is based on list index (1-based vs 0-based).  LOCATIONS
        # are inserted in the same order, so we convert index ➜ id.
        city, state = LOCATIONS[loc_idx_in_list - 1]  # list is 0-indexed
        loc_id = loc_map[(city, state)]
        iso_id = iso_map[iso_name]
        cur.execute(
            """
            INSERT INTO plants
                  (plant_name, iso_market_id, location_id, in_service_year, acquired_date, status)
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            (plant_name, iso_id, loc_id, year, acquired_date, status),
        )

    # build a plant name ➜ id map
    cur.execute("SELECT id, plant_name FROM plants;")
    plant_id_map = {name: idx for idx, name in cur.fetchall()}

    # ---------- insert reactors ----------
    for plant_name, rtype_name, cap in REACTORS:
        cur.execute(
            """
            INSERT INTO reactors (plant_id, reactor_type_id, capacity_mw)
            VALUES (?, ?, ?);
            """,
            (
                plant_id_map[plant_name],
                rtype_map[rtype_name],
                cap,
            ),
        )

    # ---------- insert regulatory events (noise) ----------
    for plant_name, desc, date in REG_EVENTS:
        cur.execute(
            "INSERT INTO regulatory_events (plant_id, event_desc, event_date) VALUES (?,?,?);",
            (plant_id_map[plant_name], desc, date),
        )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database with additional complexity",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)
    print(f"[synthetic_db_generator_augmented] Database successfully written to: {args.output}")


if __name__ == "__main__":
    main()
