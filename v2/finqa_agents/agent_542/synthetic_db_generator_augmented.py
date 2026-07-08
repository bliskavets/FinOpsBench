#!/usr/bin/env python3
"""synthetic_db_generator_augmented.py
--------------------------------------------------------------------
Augmented synthetic database generator for the International TV
Networks scenario.  This file **extends** the minimal database built
in `synthetic_db_generator.py` by introducing additional tables and
rows so that reasoning over the data requires more hops and, therefore,
poses a harder challenge for autonomous agents.

Schema (v2 – augmented)
=======================
    distributions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL          -- e.g. "pay", "fta", "broadcast"
    )

    services (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        distribution_id INTEGER NOT NULL REFERENCES distributions(id),
        launch_year INTEGER NOT NULL       -- extra, irrelevant for answer
    )

    regions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL          -- e.g. "Global", "Europe" …
    )

    service_regions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        service_id INTEGER NOT NULL REFERENCES services(id),
        region_id INTEGER NOT NULL REFERENCES regions(id)
    )

    subscriber_metrics (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        service_id INTEGER NOT NULL REFERENCES services(id),
        metric_date TEXT NOT NULL,         -- ISO date, e.g. "2017-12-31"
        subscribers_mln INTEGER NOT NULL   -- the figure we ultimately need
    )

Only the **subscriber_metrics** table contains the numbers that matter
for the final answer, but fetching them now requires at least two joins:
`services -> subscriber_metrics` and `services -> distributions`.
--------------------------------------------------------------------
"""
import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ------------------------------------------------------------------
# Static (deterministic) data used to populate the augmented DB
# ------------------------------------------------------------------
DISTRIBUTIONS: List[str] = ["pay", "fta", "broadcast"]

# Regions are *completely irrelevant* for answering the question but
# they add noise and possible "trap" paths.
REGIONS: List[str] = [
    "Global",
    "Europe",
    "North America",
    "LATAM",
    "APAC",
]

# (name, distribution_name, launch_year, subscribers_mln)
SERVICES_DATA: List[Tuple[str, str, int, int]] = [
    # FTA & broadcast (high figures; irrelevant for pay-TV question)
    ("Quest", "fta", 2009, 66),
    ("Dsport", "fta", 2010, 43),
    ("Nordic Broadcast Networks (a)", "broadcast", 2007, 34),
    ("Quest Red", "fta", 2011, 27),
    ("Giallo", "fta", 2012, 25),
    ("Frisbee", "fta", 2012, 25),
    ("Focus", "fta", 2012, 25),
    ("K2", "fta", 2012, 25),
    ("Nove", "fta", 2013, 25),
    # PAY services (the domain of interest)
    ("Discovery HD World", "pay", 2008, 17),
    ("Dkiss", "pay", 2016, 15),
    ("Explore World HD", "pay", 2012, 14),   # decoy
    ("Nature Plus", "pay", 2013, 13),        # decoy
    ("Shed", "pay", 2009, 12),
    ("Discovery HD Theater", "pay", 2005, 11),
    ("Discovery History", "pay", 1998, 10),
    ("Discovery Civilization", "pay", 2000, 8),
    ("Discovery World", "pay", 2001, 6),
    ("Discovery en Espanol (U.S.)", "pay", 1998, 6),
    ("Discovery Familia (U.S.)", "pay", 2005, 6),
    ("Discovery Historia", "pay", 2002, 6),
]

# Helper mapping from distribution name -> surrogate ID (populated later)
DIST_NAME_TO_ID = {}

# ------------------------------------------------------------------
# Database builder
# ------------------------------------------------------------------

def build_augmented_database(db_path: str) -> None:
    """Create and populate the *augmented* SQLite database at `db_path`."""

    # Ensure parent directory exists (helpful when custom paths are used)
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing schema to keep the script idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS subscriber_metrics;
        DROP TABLE IF EXISTS service_regions;
        DROP TABLE IF EXISTS regions;
        DROP TABLE IF EXISTS services;
        DROP TABLE IF EXISTS distributions;
        """
    )

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE distributions (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE services (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            name             TEXT UNIQUE NOT NULL,
            distribution_id  INTEGER NOT NULL,
            launch_year      INTEGER NOT NULL,
            FOREIGN KEY (distribution_id) REFERENCES distributions(id)
        );

        CREATE TABLE regions (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE service_regions (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            service_id INTEGER NOT NULL,
            region_id  INTEGER NOT NULL,
            FOREIGN KEY (service_id) REFERENCES services(id),
            FOREIGN KEY (region_id)  REFERENCES regions(id)
        );

        CREATE TABLE subscriber_metrics (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            service_id       INTEGER NOT NULL,
            metric_date      TEXT NOT NULL,
            subscribers_mln  INTEGER NOT NULL,
            FOREIGN KEY (service_id) REFERENCES services(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert distributions and keep IDs in memory for FK assignment
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO distributions (name) VALUES (?)",
        [(d,) for d in DISTRIBUTIONS],
    )
    conn.commit()

    # Build helper mapping distribution name -> id
    cur.execute("SELECT id, name FROM distributions")
    for _id, _name in cur.fetchall():
        DIST_NAME_TO_ID[_name.lower()] = _id

    # ------------------------------------------------------------------
    # Insert regions (completely unnecessary for the answer, but noise)
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO regions (name) VALUES (?)",
        [(r,) for r in REGIONS],
    )
    conn.commit()

    # Grab all region IDs for random assignment later (we keep it simple)
    cur.execute("SELECT id FROM regions")
    region_ids = [row[0] for row in cur.fetchall()]

    # ------------------------------------------------------------------
    # Insert services and their metrics
    # ------------------------------------------------------------------
    for name, dist_name, launch_year, subs in SERVICES_DATA:
        dist_id = DIST_NAME_TO_ID[dist_name.lower()]
        cur.execute(
            "INSERT INTO services (name, distribution_id, launch_year) VALUES (?, ?, ?)",
            (name, dist_id, launch_year),
        )
        service_id = cur.lastrowid

        # Subscriber metric for 2017-12-31
        cur.execute(
            "INSERT INTO subscriber_metrics (service_id, metric_date, subscribers_mln) "
            "VALUES (?, ?, ?)",
            (service_id, "2017-12-31", subs),
        )

        # Noise: assign service to 1–3 random regions (deterministic via modulo)
        # This adds irrelevant rows and possible dead-ends for the agent.
        for idx, region_id in enumerate(region_ids):
            if (service_id + region_id) % 3 == 0:  # arbitrary deterministic rule
                cur.execute(
                    "INSERT INTO service_regions (service_id, region_id) VALUES (?, ?)",
                    (service_id, region_id),
                )

    conn.commit()
    conn.close()

    print(f"Augmented synthetic database created at: {db_path}")


# ------------------------------------------------------------------
# CLI entry-point
# ------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Build the *augmented* synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_database(args.output)
