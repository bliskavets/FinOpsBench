import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
This script creates a *richer* synthetic finance database than the one used in the
basic environment.  The extra structure (separate entity tables, foreign keys and
many irrelevant rows) is intended to make the reasoning path longer and thus
harder for an agentic model, while still keeping the information required to
answer the Teleflex ROI question fully intact.

Schema overview
---------------
1. company
   id INTEGER PRIMARY KEY
   name TEXT UNIQUE NOT NULL
   sector TEXT
   country TEXT

2. market_index
   id INTEGER PRIMARY KEY
   name TEXT UNIQUE NOT NULL

3. yearly_performance
   id INTEGER PRIMARY KEY
   entity_type TEXT CHECK(entity_type IN ('company','index')) NOT NULL
   entity_id INTEGER NOT NULL          -- foreign‐key target depends on entity_type
   year INTEGER NOT NULL
   index_value REAL NOT NULL           -- value of hypothetical $100 basket
   UNIQUE(entity_type, entity_id, year)

Foreign-key constraints are declared but deferred so that a single table can
reference *either* companies or indices depending on the entity_type.  (This is
allowed in SQLite when "PRAGMA foreign_keys = ON" together with the real table
names in the REFERENCES clause.)
"""

TELEFLEX_VALUES = [
    (2012, 100.0),
    (2013, 134.0),
    (2014, 166.0),
    (2015, 192.0),
    (2016, 237.0),
    (2017, 368.0),
]

SP500_VALUES = [
    (2012, 100.0),
    (2013, 132.0),
    (2014, 151.0),
    (2015, 153.0),
    (2016, 171.0),
    (2017, 208.0),
]

HC_EQUIP_VALUES = [
    (2012, 100.0),
    (2013, 128.0),
    (2014, 161.0),
    (2015, 171.0),
    (2016, 181.0),
    (2017, 238.0),
]

distractor_companies = [
    ("Medtronic plc", "Health Care", "Ireland"),
    ("Johnson & Johnson", "Health Care", "USA"),
    ("Tesla, Inc.", "Consumer Discretionary", "USA"),
    ("Alphabet Inc.", "Communication Services", "USA"),
]

distractor_years = list(range(2008, 2023))


def create_connection(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS company (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            sector TEXT,
            country TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS market_index (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS yearly_performance (
            id INTEGER PRIMARY KEY,
            entity_type TEXT CHECK(entity_type IN ('company','index')) NOT NULL,
            entity_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            index_value REAL NOT NULL,
            UNIQUE(entity_type, entity_id, year),
            FOREIGN KEY(entity_id) REFERENCES company(id) DEFERRABLE INITIALLY DEFERRED
        );
        """
    )

    conn.commit()


def _insert_many(cur, sql: str, rows: List[Tuple]):
    cur.executemany(sql, rows)


def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert primary company + distractors
    companies = [
        ("Teleflex Incorporated", "Health Care", "USA"),
    ] + distractor_companies

    _insert_many(
        cur,
        "INSERT OR IGNORE INTO company(name, sector, country) VALUES (?,?,?);",
        companies,
    )

    # Insert indices
    indices = [
        ("S&P 500 Index",),
        ("S&P 500 HealthCare Equipment & Supply Index",),
    ]
    _insert_many(cur, "INSERT OR IGNORE INTO market_index(name) VALUES (?);", indices)
    conn.commit()

    # Helper maps to look up IDs just inserted
    cur.execute("SELECT id, name FROM company;")
    company_id_map = {name: cid for cid, name in cur.fetchall()}

    cur.execute("SELECT id, name FROM market_index;")
    index_id_map = {name: iid for iid, name in cur.fetchall()}

    # Insert Teleflex, SP500 and HC equipment rows (correct data)
    perf_rows: List[Tuple] = []

    teleflex_id = company_id_map["Teleflex Incorporated"]
    for yr, val in TELEFLEX_VALUES:
        perf_rows.append(("company", teleflex_id, yr, val))

    sp500_id = index_id_map["S&P 500 Index"]
    for yr, val in SP500_VALUES:
        perf_rows.append(("index", sp500_id, yr, val))

    hc_id = index_id_map["S&P 500 HealthCare Equipment & Supply Index"]
    for yr, val in HC_EQUIP_VALUES:
        perf_rows.append(("index", hc_id, yr, val))

    # Insert distractor performance rows for other companies & random years
    for comp_name, _, _ in distractor_companies:
        cid = company_id_map[comp_name]
        for yr in distractor_years:
            if (comp_name == "Tesla, Inc." and yr in range(2012, 2018)):
                # Give Tesla explosive growth to distract the agent
                base = 100.0
                val = base * (1 + 0.35) ** (yr - 2012)
            else:
                val = random.uniform(80, 400)
            perf_rows.append(("company", cid, yr, round(val, 2)))

    # Some indexes get noise values for other years
    for iid in index_id_map.values():
        for yr in distractor_years:
            if (yr, iid) not in {(*entry, sp500_id) for entry in SP500_VALUES} and (
                yr, iid
            ) not in {(*entry, hc_id) for entry in HC_EQUIP_VALUES}:
                val = random.uniform(80, 260)
                perf_rows.append(("index", iid, yr, round(val, 2)))

    _insert_many(
        cur,
        """
        INSERT OR REPLACE INTO yearly_performance(entity_type, entity_id, year, index_value)
        VALUES (?,?,?,?);
        """,
        perf_rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite db file path")
    args = parser.parse_args()

    # Recreate db each run for determinism
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = create_connection(args.output)
    try:
        create_tables(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
