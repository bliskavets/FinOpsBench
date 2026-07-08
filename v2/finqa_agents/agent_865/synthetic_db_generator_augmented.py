#!/usr/bin/env python3
"""
synthetic_db_generator_augmented.py
--------------------------------------------------
This *augmented* generator builds a significantly richer SQLite schema than
 the minimal version.  It is intentionally over-engineered so that an agent
 must navigate several tables (and ignore a lot of red-herring data) to find
 just two numbers that matter for the final answer.

Schema (only a subset is actually needed for the correct answer):
 1. entities                – master list (companies, indices, etc.)
 2. dates                   – trading-calendar table with metadata
 3. cumulative_returns      – cumulative return series (base 100 on 2013-12-09)
 4. sectors                 – maps companies to GICS sectors          (noise)
 5. price_history           – daily closing prices                    (noise)

Only cumulative_returns for two specific entities on 2015-12-31 are required
 for the task, but hundreds of additional rows are inserted to create
 distraction.
"""
import argparse
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

# ----------------------------- helpers ----------------------------------

def daterange(start: date, end: date, step: int = 1):
    cur = start
    while cur <= end:
        yield cur
        cur += timedelta(days=step)

# ----------------------------- generator --------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS entities (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL,
            type    TEXT CHECK(type IN ('company','index')) NOT NULL
        );

        CREATE TABLE IF NOT EXISTS dates (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            iso_date    TEXT UNIQUE NOT NULL,
            year        INTEGER NOT NULL,
            quarter     INTEGER NOT NULL,
            trading_day INTEGER NOT NULL  -- 1/0 flag
        );

        CREATE TABLE IF NOT EXISTS cumulative_returns (
            entity_id   INTEGER NOT NULL REFERENCES entities(id),
            date_id     INTEGER NOT NULL REFERENCES dates(id),
            value       REAL NOT NULL,
            PRIMARY KEY (entity_id, date_id)
        );

        -- Noise tables ----------------------------------------------------
        CREATE TABLE IF NOT EXISTS sectors (
            entity_id   INTEGER PRIMARY KEY REFERENCES entities(id),
            sector      TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS price_history (
            entity_id   INTEGER NOT NULL REFERENCES entities(id),
            date_id     INTEGER NOT NULL REFERENCES dates(id),
            close       REAL NOT NULL,
            PRIMARY KEY (entity_id, date_id)
        );
        """
    )
    conn.commit()


def seed_dates(conn: sqlite3.Connection):
    """Populate the calendar with every day from 2013-12-01 through 2015-12-31."""
    start = date(2013, 12, 1)
    end = date(2015, 12, 31)
    rows = []
    for d in daterange(start, end):
        trading = 0 if d.weekday() >= 5 else 1  # Mon-Fri only
        rows.append((d.isoformat(), d.year, (d.month - 1) // 3 + 1, trading))
    cur = conn.cursor()
    cur.executemany(
        """INSERT OR IGNORE INTO dates (iso_date, year, quarter, trading_day)
           VALUES (?,?,?,?);""",
        rows,
    )
    conn.commit()


def _get_date_id(conn: sqlite3.Connection, iso_date: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM dates WHERE iso_date = ?", (iso_date,))
    row = cur.fetchone()
    if not row:
        raise ValueError(f"Date {iso_date} not in calendar – logic error in generator.")
    return row[0]


def seed_entities(conn: sqlite3.Connection):
    cur = conn.cursor()
    entities = [
        ("American Airlines Group Inc.", "company"),
        ("AMEX Airline Index", "index"),
        ("S&P 500", "index"),
        # --- lots of irrelevant entities to increase search space -----
        ("Delta Air Lines", "company"),
        ("United Airlines Holdings", "company"),
        ("NASDAQ Composite", "index"),
        ("Dow Jones Industrial Average", "index"),
        ("Tesla, Inc.", "company"),
    ]
    cur.executemany("INSERT INTO entities (name, type) VALUES (?,?);", entities)
    conn.commit()

    # Also seed sectors for companies (noise only)
    sector_map = {
        "American Airlines Group Inc.": "Industrials",
        "Delta Air Lines": "Industrials",
        "United Airlines Holdings": "Industrials",
        "Tesla, Inc.": "Consumer Discretionary",
    }
    sector_rows = []
    for name, sector in sector_map.items():
        cur.execute("SELECT id FROM entities WHERE name = ?", (name,))
        ent_id = cur.fetchone()[0]
        sector_rows.append((ent_id, sector))
    cur.executemany("INSERT INTO sectors (entity_id, sector) VALUES (?,?);", sector_rows)
    conn.commit()


def seed_cumulative_returns(conn: sqlite3.Connection):
    """Insert the cumulative-return series for *all* entities.
    The numbers for the three relevant entities match the disclosure exactly.
    The others are made-up noise.
    """
    cur = conn.cursor()
    # Helper to fetch IDs only once
    cur.execute("SELECT id, name FROM entities")
    id_map = {name: ent_id for ent_id, name in cur.fetchall()}

    def insert(entity_name: str, iso_date: str, val: float):
        cur.execute(
            "INSERT INTO cumulative_returns (entity_id, date_id, value) VALUES (?,?,?)",
            (id_map[entity_name], _get_date_id(conn, iso_date), val),
        )

    # Data for the disclosure entities -----------------------------------
    manual_points = [
        # American Airlines Group Inc.
        ("American Airlines Group Inc.", "2013-12-09", 100),
        ("American Airlines Group Inc.", "2013-12-31", 103),
        ("American Airlines Group Inc.", "2014-12-31", 219),
        ("American Airlines Group Inc.", "2015-12-31", 175),
        # AMEX Airline Index
        ("AMEX Airline Index", "2013-12-09", 100),
        ("AMEX Airline Index", "2013-12-31", 102),
        ("AMEX Airline Index", "2014-12-31", 152),
        ("AMEX Airline Index", "2015-12-31", 127),
        # S&P 500 (irrelevant to final answer)
        ("S&P 500", "2013-12-09", 100),
        ("S&P 500", "2013-12-31", 102),
        ("S&P 500", "2014-12-31", 114),
        ("S&P 500", "2015-12-31", 113),
    ]
    for e, d, v in manual_points:
        insert(e, d, v)

    # Generate random noise series for the remaining entities ------------
    noise_entities = [
        "Delta Air Lines",
        "United Airlines Holdings",
        "NASDAQ Composite",
        "Dow Jones Industrial Average",
        "Tesla, Inc.",
    ]
    for ent in noise_entities:
        base = 100.0
        for yr in (2013, 2014, 2015):
            iso = f"{yr}-12-31" if yr != 2013 else "2013-12-09"
            insert(ent, iso, round(base, 2))
            base *= random.uniform(0.8, 1.4)
    conn.commit()


# -----------------------------------------------------------------------

def main(db_path: str):
    # Ensure directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        seed_dates(conn)
        seed_entities(conn)
        seed_cumulative_returns(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic finance DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite DB output path")
    args = parser.parse_args()
    main(args.output)
