import argparse
import sqlite3
from datetime import date

"""
synthetic_db_generator_augmented.py

Creates a *richer* SQLite database than the minimal one.  The structure is
now split across multiple tables and contains distracting, non-essential
information in order to increase the reasoning difficulty for agents that
must eventually compute the **total leased square footage of distribution
properties**.

Schema outline
==============
1. facilities
   • id (PK)
   • location               – textual name exactly as appears in report
   • classification         – "distribution", "mixing", "office", etc.

2. property_units           – each physical unit tied to a facility
   • id (PK)
   • facility_id  (FK → facilities.id)
   • square_footage (INTEGER)
   • ownership      (TEXT) – "owned" / "leased"
   • effective_from (DATE) – when this unit became available (noise)

3. legal_cases  (noise table unrelated to the task)
4. safety_incidents (noise table unrelated to the task)

Important design choice
-----------------------
Only property_units that belong to facilities whose *classification* is
"distribution" OR "mixing" are relevant for the final answer.  Some extra
leased office locations are inserted as decoys so that naïve agents that
aggregate *all* leased units will arrive at an incorrect total.

The answer remains 373 000 (309 000 + 64 000) square feet, originating from:
• Hagerstown Maryland (leased extension) – 309 000 sqft (distribution)
• Lakewood Washington (mixing centre)   –  64 000 sqft (mixing)

Additional leased premises (Nashville, Scottsdale) are *offices* and should
NOT be counted by a correct strategy.
"""

# ---------------------------------------------------------------------------
# Data to insert
# ---------------------------------------------------------------------------

FACILITIES = [
    # (location, classification)
    ("frankfort new york ( a )",      "distribution"),
    ("franklin kentucky",            "distribution"),
    ("pendleton indiana",            "distribution"),
    ("macon georgia",                "distribution"),
    ("waco texas",                   "distribution"),
    ("casa grande arizona",          "distribution"),
    ("hagerstown maryland ( b )",    "distribution"),  # owned centre
    # Note: leased extension uses same location; we still model as single facility
    ("waverly nebraska",             "distribution"),
    ("seguin texas ( c )",           "mixing"),   # owned, high-volume bulk products
    ("lakewood washington",          "mixing"),   # leased
    ("longview texas ( c )",         "mixing"),   # owned
    # Office & HQ locations – distraction
    ("brentwood tennessee store support center", "office"),
    ("nashville merchandising innovation center", "office"),
    ("scottsdale petsense corporate hq",          "office"),
]

# Each tuple: (facility_location, square_footage, ownership, effective_from)
PROPERTY_UNITS = [
    ("frankfort new york ( a )",      924_000, "owned",  date(2018, 10, 1)),
    ("franklin kentucky",            833_000, "owned",  date(2015, 5, 1)),
    ("pendleton indiana",            764_000, "owned",  date(2014, 1, 1)),
    ("macon georgia",                684_000, "owned",  date(2013, 6, 1)),
    ("waco texas",                   666_000, "owned",  date(2012, 8, 1)),
    ("casa grande arizona",          650_000, "owned",  date(2011, 3, 1)),
    ("hagerstown maryland ( b )",    482_000, "owned",  date(2010, 9, 1)),
    # leased extension – relevant
    ("hagerstown maryland ( b )",    309_000, "leased", date(2017, 2, 1)),
    ("waverly nebraska",             592_000, "owned",  date(2009, 11, 1)),
    ("seguin texas ( c )",            71_000, "owned",  date(2016, 4, 1)),
    # leased mixing centre – relevant
    ("lakewood washington",           64_000, "leased", date(2016, 7, 1)),
    ("longview texas ( c )",          63_000, "owned",  date(2016, 7, 1)),

    # Office locations (noise) -----------------------------------------
    ("brentwood tennessee store support center",   260_000, "owned",  date(2008, 10, 1)),
    ("nashville merchandising innovation center",  32_000,  "leased", date(2015, 1, 1)),
    ("scottsdale petsense corporate hq",            8_000,  "leased", date(2016, 5, 1)),
]

# Some legal cases / safety incident rows (noise) ---------------------------
LEGAL_CASES = [
    ("LC-2018-TX-01", "waco texas", "settled", date(2019, 3, 14)),
    ("LC-2019-AZ-04", "casa grande arizona", "open", date(2020, 7, 2)),
]

SAFETY_INCIDENTS = [
    ("SI-2021-IN-11", "pendleton indiana",  "minor injury", date(2021, 11, 8)),
]

# ---------------------------------------------------------------------------


def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable FK enforcement (SQLite off by default)
    cur.execute("PRAGMA foreign_keys = ON;")

    # -------------------- schema creation ---------------------------------
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS facilities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location TEXT NOT NULL UNIQUE,
            classification TEXT NOT NULL   -- e.g. distribution, mixing, office
        );

        CREATE TABLE IF NOT EXISTS property_units (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            facility_id INTEGER NOT NULL,
            square_footage INTEGER NOT NULL,
            ownership TEXT NOT NULL,          -- owned / leased
            effective_from DATE NOT NULL,
            FOREIGN KEY (facility_id) REFERENCES facilities(id) ON DELETE CASCADE
        );

        -- Noise tables ----------------------------------------------------
        CREATE TABLE IF NOT EXISTS legal_cases (
            id TEXT PRIMARY KEY,
            location TEXT NOT NULL,
            status TEXT NOT NULL,
            opened DATE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS safety_incidents (
            id TEXT PRIMARY KEY,
            location TEXT NOT NULL,
            severity TEXT NOT NULL,
            incident_date DATE NOT NULL
        );
        """
    )

    # -------------------- Populate facilities -----------------------------
    for location, classification in FACILITIES:
        cur.execute(
            "INSERT OR IGNORE INTO facilities (location, classification) VALUES (?, ?);",
            (location, classification),
        )

    # -------------------- Populate property units -------------------------
    for loc, sqft, own, eff in PROPERTY_UNITS:
        # fetch facility id
        cur.execute("SELECT id FROM facilities WHERE location = ?;", (loc,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Facility '{loc}' missing (internal inconsistency).")
        facility_id = row[0]
        cur.execute(
            """
            INSERT INTO property_units (facility_id, square_footage, ownership, effective_from)
            VALUES (?, ?, ?, ?);
            """,
            (facility_id, sqft, own.lower(), eff.isoformat()),
        )

    # -------------------- Noise tables ------------------------------------
    cur.executemany(
        "INSERT OR IGNORE INTO legal_cases (id, location, status, opened) VALUES (?, ?, ?, ?);",
        [(cid, loc, status, opened.isoformat()) for cid, loc, status, opened in LEGAL_CASES],
    )

    cur.executemany(
        "INSERT OR IGNORE INTO safety_incidents (id, location, severity, incident_date) VALUES (?, ?, ?, ?);",
        [(sid, loc, sev, when.isoformat()) for sid, loc, sev, when in SAFETY_INCIDENTS],
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic DB written to {args.output}")


if __name__ == "__main__":
    main()
