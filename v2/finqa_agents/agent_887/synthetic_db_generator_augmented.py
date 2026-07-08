import argparse
import os
import sqlite3
from typing import List, Tuple

"""
Corrected synthetic_db_generator_augmented.py
--------------------------------------------
This version fixes the runtime error that occurred in the previous
iteration ("sqlite3.OperationalError: no such table: yearly_events").
The root-cause was that the script attempted to INSERT rows into the
`yearly_events` table **before** the table had actually been created.

The corrected order of operations is now:
  1. Create *reference* tables (`fleet_categories`, `event_categories`).
  2. Create *fact* table `yearly_events` **before** inserting any rows.
  3. Populate `yearly_events`.
  4. Create *detail* table `event_details` and populate it.

No other changes were required; the data remains identical to the prior
version so that the ground-truth answer (net fleet change = −16) is still
obtainable.
"""

DB_FILENAME_DEFAULT = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _exec_many(cur: sqlite3.Cursor, sql: str, rows: List[Tuple]):
    """Wrapper around executemany() that ignores empty input lists."""
    if rows:
        cur.executemany(sql, rows)


# ---------------------------------------------------------------------------
# Database creation logic
# ---------------------------------------------------------------------------

def create_augmented_db(db_path: str):
    # Start fresh each time for deterministic behaviour
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enforce foreign-key constraints
    cur.execute("PRAGMA foreign_keys = ON;")

    # --------------------------------------------------------------
    # 1. Reference tables
    # --------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE fleet_categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE event_categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    fleets = [("mainline",), ("regional",)]
    events = [
        ("delivery",),
        ("retirement",),
        ("storage",),
        ("maintenance",),
        ("order",),
    ]
    _exec_many(cur, "INSERT INTO fleet_categories (name) VALUES (?);", fleets)
    _exec_many(cur, "INSERT INTO event_categories (name) VALUES (?);", events)

    # Build look-up dictionaries for FK ids
    cur.execute("SELECT id, name FROM fleet_categories;")
    fleet_id = {name: fid for fid, name in cur.fetchall()}
    cur.execute("SELECT id, name FROM event_categories;")
    event_id = {name: eid for eid, name in cur.fetchall()}

    # --------------------------------------------------------------
    # 2. Fact table: yearly_events  <-- *created before inserts*
    # --------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE yearly_events (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            year         INTEGER NOT NULL,
            fleet_cat_id INTEGER NOT NULL REFERENCES fleet_categories(id) ON DELETE CASCADE,
            event_cat_id INTEGER NOT NULL REFERENCES event_categories(id) ON DELETE CASCADE,
            note         TEXT
        );
        """
    )

    yearly_rows = [
        # --- Ground-truth rows for 2016 mainline ---
        (2016, fleet_id["mainline"], event_id["delivery"],   "Scheduled fleet renewal – new deliveries"),
        (2016, fleet_id["mainline"], event_id["retirement"], "Retired older aircraft as part of renewal"),

        # --- Distractor rows (regional 2016) ---
        (2016, fleet_id["regional"], event_id["delivery"],   "Regional deliveries"),
        (2016, fleet_id["regional"], event_id["retirement"], "Regional retirements"),
        (2016, fleet_id["regional"], event_id["storage"],    "One aircraft stored temporarily"),

        # --- Other years for noise ---
        (2015, fleet_id["mainline"], event_id["delivery"],   "Prior year deliveries"),
        (2015, fleet_id["mainline"], event_id["retirement"], "Prior year retirements"),
        (2017, fleet_id["mainline"], event_id["delivery"],   "Subsequent year deliveries"),
        (2017, fleet_id["mainline"], event_id["retirement"], "Subsequent year retirements"),
    ]

    _exec_many(
        cur,
        "INSERT INTO yearly_events (year, fleet_cat_id, event_cat_id, note) VALUES (?,?,?,?);",
        yearly_rows,
    )

    # --------------------------------------------------------------
    # 3. Detail table: event_details
    # --------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE event_details (
            event_id      INTEGER NOT NULL REFERENCES yearly_events(id) ON DELETE CASCADE,
            aircraft_type TEXT    NOT NULL,
            count         INTEGER NOT NULL CHECK(count >= 0)
        );
        """
    )

    # Gather IDs back so we can insert details
    cur.execute("SELECT id, year, fleet_cat_id, event_cat_id FROM yearly_events;")
    event_rows = cur.fetchall()  # (id, year, fleetCat, eventCat)

    detail_rows: List[Tuple[int, str, int]] = []
    for eid, yr, fcid, ecid in event_rows:
        fleet_name  = [k for k, v in fleet_id.items() if v == fcid][0]
        event_name  = [k for k, v in event_id.items() if v == ecid][0]

        # Ground truth rows -------------------------------------------------
        if yr == 2016 and fleet_name == "mainline" and event_name == "delivery":
            detail_rows.extend([
                (eid, "Airbus A321",      40),
                (eid, "Boeing 737-800",   15),  # 40 + 15 = 55
            ])
        elif yr == 2016 and fleet_name == "mainline" and event_name == "retirement":
            detail_rows.extend([
                (eid, "McDonnell Douglas MD-80", 57),
                (eid, "Boeing 757-200",          14),  # 57 + 14 = 71
            ])

        # Distractor but plausible rows ------------------------------------
        elif yr == 2016 and fleet_name == "regional" and event_name == "delivery":
            detail_rows.extend([
                (eid, "Embraer 175",      38),
                (eid, "Bombardier CRJ-900", 23),  # total 61
            ])
        elif yr == 2016 and fleet_name == "regional" and event_name == "retirement":
            detail_rows.extend([
                (eid, "CRJ-200", 28),
                (eid, "ERJ-145", 13),  # total 41
            ])
        elif yr == 2016 and fleet_name == "regional" and event_name == "storage":
            detail_rows.append((eid, "Embraer ERJ-140", 1))

        # Decoy prior / subsequent years -----------------------------------
        elif yr == 2015 and fleet_name == "mainline" and event_name == "delivery":
            detail_rows.append((eid, "A321", 60))
        elif yr == 2015 and fleet_name == "mainline" and event_name == "retirement":
            detail_rows.append((eid, "757-200", 30))
        elif yr == 2017 and fleet_name == "mainline" and event_name == "delivery":
            detail_rows.append((eid, "B787-9", 20))
        elif yr == 2017 and fleet_name == "mainline" and event_name == "retirement":
            detail_rows.append((eid, "767-300ER", 18))

    _exec_many(
        cur,
        "INSERT INTO event_details (event_id, aircraft_type, count) VALUES (?,?,?);",
        detail_rows,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance SQLite DB (corrected)."
    )
    parser.add_argument("--output", default=DB_FILENAME_DEFAULT, help="Output path for SQLite DB")
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
