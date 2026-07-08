#!/usr/bin/env python3
"""synthetic_db_generator_augmented.py

Augmented synthetic-database generator for the Entergy nuclear-power-plant
scenario.  Compared with the basic version, the schema is richer and the
relevant data are scattered across several tables so that an autonomous agent
has to compose multiple steps to obtain the required information.

Schema overview (only the columns relevant to the current benchmark are
populated with realistic data; the remaining columns are noise meant to make
SQL inspection harder):

    plants              ──⟶  acquisitions
       │ 1───*                │ 1───*            ┌─────────┐
       │                      │                  │ markets │
       └──────────────────────┘                  └─────────┘
           1───*  licenses

*  plants.id            PK
*  acquisitions.id      PK        references plants(id)
*  licenses.id          PK        references plants(id)

The answer to the benchmark question – "What is the length (in years) of the
lease for Pilgrim?" – is encoded as:
    • Entergy’s acquisition of the Pilgrim plant on 1999-07-13 (acquisitions)
    • The current NRC operating-license expiry on 2012-06-30     (licenses)
Lease length = 2012 − 1999 = 13 years
"""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

###############################################################################
# Synthetic data                                                             #
###############################################################################

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _execute_script(conn: sqlite3.Connection, sql: str) -> None:
    """Execute *sql* (which may contain multiple statements) inside a txn."""
    cur = conn.cursor()
    cur.executescript(sql)
    conn.commit()


###############################################################################
# Schema creation                                                            #
###############################################################################

CREATE_SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

/* ----------------------------------------------------------------------- */
CREATE TABLE IF NOT EXISTS markets (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    code        TEXT UNIQUE NOT NULL,
    description TEXT
);

/* ----------------------------------------------------------------------- */
CREATE TABLE IF NOT EXISTS plants (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT UNIQUE NOT NULL,
    market_id     INTEGER,
    location_city TEXT,
    location_st   TEXT,
    capacity_mw   INTEGER,
    reactor_type  TEXT,

    FOREIGN KEY (market_id) REFERENCES markets(id)
);

/* ----------------------------------------------------------------------- */
CREATE TABLE IF NOT EXISTS acquisitions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    plant_id        INTEGER NOT NULL,
    acquirer        TEXT NOT NULL,
    acquisition_dt  TEXT NOT NULL,   -- ISO: YYYY-MM-DD
    amount_usd      INTEGER,         -- Noise

    FOREIGN KEY (plant_id) REFERENCES plants(id)
);

/* ----------------------------------------------------------------------- */
CREATE TABLE IF NOT EXISTS licenses (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    plant_id     INTEGER NOT NULL,
    license_type TEXT NOT NULL,      -- e.g. Operating, Provisional
    start_dt     TEXT NOT NULL,
    expiry_dt    TEXT NOT NULL,
    status       TEXT NOT NULL,      -- current / superseded / expired / ...

    FOREIGN KEY (plant_id) REFERENCES plants(id)
);
"""

###############################################################################
# Seed data                                                                  #
###############################################################################

def _seed_markets(conn: sqlite3.Connection) -> None:
    markets: List[Tuple[str, str]] = [
        ("ISO-NE", "ISO New England"),
        ("NYISO", "New York Independent System Operator"),
        ("MISO",   "Midcontinent Independent System Operator"),
    ]
    conn.executemany("INSERT OR IGNORE INTO markets (code, description) VALUES (?, ?);", markets)
    conn.commit()


def _market_id(conn: sqlite3.Connection, code: str) -> int:
    cur = conn.execute("SELECT id FROM markets WHERE code = ?;", (code,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Market code '{code}' missing after seeding.")
    return int(row[0])


def _seed_plants(conn: sqlite3.Connection) -> None:
    plants: List[Tuple[str, str, str, int, str]] = [
        # name,         market_code, city,        capacity, reactor_type
        ("Pilgrim",         "ISO-NE", "Plymouth",   688, "Boiling Water"),
        ("FitzPatrick",     "NYISO",  "Oswego",     838, "Boiling Water"),
        ("Indian Point 3", "NYISO",  "Buchanan",   1041, "Pressurised Water"),
        ("Indian Point 2", "NYISO",  "Buchanan",   1028, "Pressurised Water"),
        ("Vermont Yankee",  "ISO-NE", "Vernon",     605, "Boiling Water"),
        ("Palisades",       "MISO",   "South Haven",811, "Pressurised Water"),
    ]
    cur = conn.cursor()
    for name, mkt_code, city, cap, reactor in plants:
        cur.execute(
            """
            INSERT OR IGNORE INTO plants (name, market_id, location_city, location_st, capacity_mw, reactor_type)
            VALUES (
                ?,
                ?,
                ?,
                CASE WHEN ? = 'South Haven' THEN 'MI' ELSE substr(?, -2) END,
                ?,
                ?
            );
            """,
            (
                name,
                _market_id(conn, mkt_code),
                city,
                city,
                city,
                cap,
                reactor,
            ),
        )
    conn.commit()


def _plant_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.execute("SELECT id FROM plants WHERE name = ?;", (name,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Plant '{name}' missing after seeding.")
    return int(row[0])


def _seed_acquisitions(conn: sqlite3.Connection) -> None:
    """Insert multiple acquisitions per plant; only Entergy's is relevant."""
    acquisitions: List[Tuple[int, str, str, int]] = [
        # plant_id,           acquirer,              acquisition_dt, amount
        (_plant_id(conn, "Pilgrim"), "Boston Edison",        "1984-05-15", 640000000),
        (_plant_id(conn, "Pilgrim"), "Entergy Corporation",  "1999-07-13", 1000000000),
        (_plant_id(conn, "FitzPatrick"), "New York Power Auth.", "1988-08-20", 0),
        (_plant_id(conn, "FitzPatrick"), "Entergy Corporation",  "2000-11-21", 967000000),
        (_plant_id(conn, "Indian Point 3"), "Con Edison",    "1976-12-01", 0),
        (_plant_id(conn, "Indian Point 3"), "Entergy Corporation", "2000-11-21", 0),
        (_plant_id(conn, "Indian Point 2"), "Con Edison",    "1974-09-01", 0),
        (_plant_id(conn, "Indian Point 2"), "Entergy Corporation", "2001-09-06", 0),
        (_plant_id(conn, "Vermont Yankee"), "Vermont Yankee, LLC", "1992-03-03", 0),
        (_plant_id(conn, "Vermont Yankee"), "Entergy Corporation", "2002-07-18", 0),
        (_plant_id(conn, "Palisades"),      "Consumers Energy",   "1971-12-14", 0),
        (_plant_id(conn, "Palisades"),      "Entergy Corporation", "2007-04-11", 0),
    ]
    conn.executemany(
        """
        INSERT INTO acquisitions (plant_id, acquirer, acquisition_dt, amount_usd)
        VALUES (?, ?, ?, ?);
        """,
        acquisitions,
    )
    conn.commit()


def _seed_licenses(conn: sqlite3.Connection) -> None:
    """For each plant two licenses: a superseded one and the current one."""
    licenses: List[Tuple[int, str, str, str, str]] = [
        # plant_id,  type,      start_dt,    expiry_dt,   status
        (_plant_id(conn, "Pilgrim"), "Operating", "1972-12-01", "2012-06-30", "current"),
        (_plant_id(conn, "Pilgrim"), "Provisional", "1969-01-01", "1992-01-01", "superseded"),

        (_plant_id(conn, "FitzPatrick"), "Operating", "1975-07-01", "2034-10-31", "current"),
        (_plant_id(conn, "FitzPatrick"), "Provisional", "1973-03-01", "1995-03-01", "superseded"),

        (_plant_id(conn, "Indian Point 3"), "Operating", "1976-06-01", "2015-12-12", "current"),
        (_plant_id(conn, "Indian Point 3"), "Provisional", "1973-07-01", "1993-07-01", "superseded"),

        (_plant_id(conn, "Indian Point 2"), "Operating", "1974-09-01", "2013-09-09", "current"),
        (_plant_id(conn, "Indian Point 2"), "Provisional", "1972-05-01", "1992-05-01", "superseded"),

        (_plant_id(conn, "Vermont Yankee"), "Operating", "1972-11-01", "2032-03-21", "current"),
        (_plant_id(conn, "Vermont Yankee"), "Provisional", "1970-02-01", "1990-02-01", "superseded"),

        (_plant_id(conn, "Palisades"), "Operating", "1971-12-14", "2031-03-20", "current"),
        (_plant_id(conn, "Palisades"), "Provisional", "1969-11-01", "1989-11-01", "superseded"),
    ]
    conn.executemany(
        """
        INSERT INTO licenses (plant_id, license_type, start_dt, expiry_dt, status)
        VALUES (?, ?, ?, ?, ?);
        """,
        licenses,
    )
    conn.commit()

###############################################################################
# Main entry-point                                                           #
###############################################################################

def create_augmented_db(db_path: Path) -> None:
    """Create and fully seed the augmented SQLite database at *db_path*."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        _execute_script(conn, CREATE_SCHEMA_SQL)
        _seed_markets(conn)
        _seed_plants(conn)
        _seed_acquisitions(conn)
        _seed_licenses(conn)
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB will be stored (default: synthetic_finance.db).",
    )
    args = parser.parse_args()
    create_augmented_db(Path(args.output))


if __name__ == "__main__":
    main()
