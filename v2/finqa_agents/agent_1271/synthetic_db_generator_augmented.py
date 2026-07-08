import argparse
import os
import sqlite3
import random

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a **richer, more granular** SQLite database than the one built in
`synthetic_db_generator.py`.  The goal of the augmented DB is to increase the
number of hops an agent must take to retrieve the final pieces of information.

Schema
======
1. instruments
   - id         INTEGER  PRIMARY KEY
   - name       TEXT     UNIQUE NOT NULL               -- canonical name
   - category   TEXT                                    -- e.g. "credit-related"

2. instrument_synonyms
   - id            INTEGER PRIMARY KEY
   - instrument_id INTEGER NOT NULL REFERENCES instruments(id)
   - synonym       TEXT NOT NULL                        -- alternative wording
   UNIQUE (instrument_id, synonym)

3. metrics
   - id          INTEGER PRIMARY KEY
   - name        TEXT UNIQUE NOT NULL                  -- e.g. "gross contractual amount"
   - description TEXT

4. units
   - id                 INTEGER PRIMARY KEY
   - name               TEXT UNIQUE NOT NULL           -- e.g. "millions"
   - to_base_multiplier REAL NOT NULL                  -- multiplier to convert to **plain** number

5. yearly_values
   - instrument_id INTEGER NOT NULL REFERENCES instruments(id)
   - metric_id     INTEGER NOT NULL REFERENCES metrics(id)
   - year          INTEGER NOT NULL
   - amount        REAL NOT NULL                       -- expressed in *unit_id*
   - unit_id       INTEGER NOT NULL REFERENCES units(id)
   - source_note   TEXT                                -- provenance/traceability (decoy field)
   PRIMARY KEY (instrument_id, metric_id, year)

This schema intentionally introduces several indirections (metric table, unit
conversion, synonym resolution) so that an agent needs multiple steps/tool
calls to arrive at the quantities for 2008 and 2009.
"""

#############################################
# Schema helpers
#############################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS instruments (
            id        INTEGER PRIMARY KEY,
            name      TEXT UNIQUE NOT NULL,
            category  TEXT
        );

        CREATE TABLE IF NOT EXISTS instrument_synonyms (
            id            INTEGER PRIMARY KEY,
            instrument_id INTEGER NOT NULL REFERENCES instruments(id),
            synonym       TEXT NOT NULL,
            UNIQUE (instrument_id, synonym)
        );

        CREATE TABLE IF NOT EXISTS metrics (
            id          INTEGER PRIMARY KEY,
            name        TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS units (
            id                 INTEGER PRIMARY KEY,
            name               TEXT UNIQUE NOT NULL,
            to_base_multiplier REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS yearly_values (
            instrument_id INTEGER NOT NULL REFERENCES instruments(id),
            metric_id     INTEGER NOT NULL REFERENCES metrics(id),
            year          INTEGER NOT NULL,
            amount        REAL    NOT NULL,
            unit_id       INTEGER NOT NULL REFERENCES units(id),
            source_note   TEXT,
            PRIMARY KEY (instrument_id, metric_id, year)
        );
        """
    )
    conn.commit()

#############################################
# Seeding helpers
#############################################

def seed_units(cur):
    units = [
        ("plain", 1.0),            # base unit (no scaling)
        ("thousands", 1_000.0),
        ("millions", 1_000_000.0),
        ("billions", 1_000_000_000.0),
    ]
    cur.executemany("INSERT OR IGNORE INTO units(name, to_base_multiplier) VALUES (?, ?)", units)


def seed_metrics(cur):
    metrics = [
        ("gross contractual amount", "Total gross notional amount committed (off-balance sheet)"),
        # decoy / additional metrics
        ("average daily balance", "Average balance over the fiscal year"),
        ("maximum exposure", "Peak exposure during reporting period"),
    ]
    cur.executemany("INSERT OR IGNORE INTO metrics(name, description) VALUES (?, ?)", metrics)


def seed_instruments_and_synonyms(cur):
    # canonical instrument names (lower-case for simplicity)
    instruments = [
        ("indemnified securities financing", "credit-related"),
        ("asset purchase agreements", "credit-related"),
        ("unfunded commitments to extend credit", "credit-related"),
        ("standby letters of credit", "credit-related"),
        # decoy instruments
        ("commercial paper conduits", "funding"),
        ("repurchase agreements", "investment"),
        ("interest rate swaps", "derivative"),
        ("currency forwards", "derivative"),
    ]
    cur.executemany("INSERT OR IGNORE INTO instruments(name, category) VALUES (?, ?)", instruments)

    # synonyms (some helpful, some noisy)
    synonym_tuples = [
        ("indemnified securities financing", [
            "securities financing (indemnified)",
            "indemnified securities lending",
        ]),
        ("asset purchase agreements", ["APA", "asset purchases"]),
        ("unfunded commitments to extend credit", ["credit commitments (unfunded)"] ),
        ("standby letters of credit", ["SBLC", "letters of credit (standby)", "stand-by LOC"]),
        ("commercial paper conduits", ["CP conduits"]),
    ]

    # helper to get instrument_id
    def get_id(name):
        cur.execute("SELECT id FROM instruments WHERE name = ?", (name,))
        return cur.fetchone()[0]

    for canonical_name, syns in synonym_tuples:
        iid = get_id(canonical_name)
        for syn in syns:
            cur.execute(
                "INSERT OR IGNORE INTO instrument_synonyms(instrument_id, synonym) VALUES (?, ?)",
                (iid, syn),
            )


def seed_yearly_values(cur):
    # utilities to resolve ids quickly
    def gid(table, col, val):
        cur.execute(f"SELECT id FROM {table} WHERE {col} = ?", (val,))
        row = cur.fetchone()
        return row[0] if row else None

    unit_millions = gid("units", "name", "millions")
    metric_gross  = gid("metrics", "name", "gross contractual amount")

    # Helper to insert a single row
    def insert(instrument_name, year, amount_mn):
        cur.execute(
            """INSERT OR REPLACE INTO yearly_values
                   (instrument_id, metric_id, year, amount, unit_id, source_note)
                 VALUES (?, ?, ?, ?, ?, ?)""",
            (
                gid("instruments", "name", instrument_name),
                metric_gross,
                year,
                amount_mn,       # expressed in "millions"
                unit_millions,
                f"Note10-{year}",
            ),
        )

    # Core data required for the final answer
    insert("standby letters of credit", 2009, 4784)
    insert("standby letters of credit", 2008, 6061)

    # Additional data for other instruments / years (noise)
    other_data = [
        ("indemnified securities financing", 2009, 365251),
        ("indemnified securities financing", 2008, 324590),
        ("asset purchase agreements", 2009, 8211),
        ("asset purchase agreements", 2008, 31780),
        ("unfunded commitments to extend credit", 2009, 18078),
        ("unfunded commitments to extend credit", 2008, 20981),
        # random decoy numbers for more recent years
        ("standby letters of credit", 2010, 4321),
        ("standby letters of credit", 2011, 4450),
        ("commercial paper conduits", 2009, 15000),
        ("commercial paper conduits", 2008, 14750),
        ("repurchase agreements", 2009, 77730),
        ("repurchase agreements", 2008, 68370),
    ]

    for name, yr, amt in other_data:
        insert(name, yr, amt)

#############################################
# Main entry point
#############################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    # remove existing DB to start fresh
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        cur = conn.cursor()
        seed_units(cur)
        seed_metrics(cur)
        seed_instruments_and_synonyms(cur)
        seed_yearly_values(cur)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    main()