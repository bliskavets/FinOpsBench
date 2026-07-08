#!/usr/bin/env python3
"""
synthetic_db_generator_augmented.py
-----------------------------------
This script **augments** the minimal database built in step-2 by creating a
richer schema and seeding additional (mostly irrelevant) data points.  The goal
is to force an agent to perform deeper reasoning (multiple hops, alias
resolution, filtering by year, etc.) while ensuring that the *correct* answer
is still encoded in the database.

Schema overview
---------------
1.  indices           – master list of all tracked indices / stocks
      id INTEGER PK
      name TEXT UNIQUE               e.g. "Comcast Class A"
      category TEXT                  one of {"equity", "broad_index", ...}

2.  aliases            – alternate names / tickers that map to a canonical
                        entry in `indices`
      alias  TEXT PRIMARY KEY        e.g. "CMCSA", "S&P 500"
      index_id INTEGER  FK → indices(id)

3.  cumulative_returns – yearly cumulative total return (base = $100 in 2010)
      id INTEGER PK
      index_id INTEGER  FK → indices(id)
      year INTEGER
      cumulative_total_return REAL

4.  economic_events    – *decoy* table containing noisy macro data that is
                        irrelevant to the task but might distract a naïve
                        agent.
      id INTEGER PK
      event_date TEXT   (YYYY-MM-DD)
      description TEXT
      impact_score REAL

Only tables (1)‒(3) are necessary for the computation; table (4) adds clutter.

How this differs from the minimal DB
------------------------------------
•   Data are now split across multiple tables (foreign-key joins required).
•   Several "noise" indices and aliases are inserted.
•   Additional years (2008‒2020) are filled with random or semi-plausible
    values to enlarge the dataset.
"""

import argparse
import os
import random
import sqlite3
from datetime import date, timedelta

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
COMCAST_CANONICAL_NAME = "Comcast Class A"
SP500_CANONICAL_NAME = "S&P 500 Stock Index"
TARGET_YEARS = {
    # year : (Comcast value, S&P value)
    2011: (110, 102),
    2012: (177, 118),
    2013: (250, 156),
    2014: (282, 177),
    2015: (279, 180),
}

NOISE_INDICES = {
    "Nasdaq Composite Index": "broad_index",
    "Dow Jones Industrial Average": "broad_index",
    "Comcast Class B": "equity",
    "Disney": "equity",
    "Time Warner Cable": "equity",
}

# Helper years for random filler data (2008-2020 inclusive)
ALL_YEARS = list(range(2008, 2021))


# ---------------------------------------------------------------------------
# Database builders
# ---------------------------------------------------------------------------

def build_schema(cur):
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        DROP TABLE IF EXISTS economic_events;
        DROP TABLE IF EXISTS cumulative_returns;
        DROP TABLE IF EXISTS aliases;
        DROP TABLE IF EXISTS indices;

        CREATE TABLE indices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            category TEXT NOT NULL
        );

        CREATE TABLE aliases (
            alias TEXT PRIMARY KEY,
            index_id INTEGER NOT NULL,
            FOREIGN KEY(index_id) REFERENCES indices(id)
        );

        CREATE TABLE cumulative_returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            index_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            cumulative_total_return REAL NOT NULL,
            FOREIGN KEY(index_id) REFERENCES indices(id)
        );

        CREATE TABLE economic_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_date TEXT NOT NULL,
            description TEXT NOT NULL,
            impact_score REAL NOT NULL
        );
        """
    )


def insert_indices_and_aliases(cur):
    # Insert canonical indices
    all_indices = {
        COMCAST_CANONICAL_NAME: "equity",
        SP500_CANONICAL_NAME: "broad_index",
        **NOISE_INDICES,
    }
    cur.executemany(
        "INSERT INTO indices (name, category) VALUES (?, ?);",
        list(all_indices.items()),
    )

    # Build alias mappings
    aliases = {
        "CMCSA": COMCAST_CANONICAL_NAME,
        "Comcast A": COMCAST_CANONICAL_NAME,
        "S&P 500": SP500_CANONICAL_NAME,
        "Standard & Poor's 500": SP500_CANONICAL_NAME,
        "DIS": "Disney",
        "TWC": "Time Warner Cable",
        "DJIA": "Dow Jones Industrial Average",
        "NASDAQ": "Nasdaq Composite Index",
    }

    # Resolve canonical IDs and insert
    for alias, canon in aliases.items():
        (idx_id,) = cur.execute(
            "SELECT id FROM indices WHERE name = ?;", (canon,)
        ).fetchone()
        cur.execute(
            "INSERT INTO aliases (alias, index_id) VALUES (?, ?);",
            (alias, idx_id),
        )


def random_walk(base: float) -> float:
    """Return next year's return based on a simple bounded random walk."""
    change = random.uniform(-15, 20)
    return max(50, base + change)  # keep reasonably positive


def insert_cumulative_returns(cur):
    # Map canonical name → id for convenience
    id_map = {
        name: idx
        for idx, name in cur.execute("SELECT id, name FROM indices;").fetchall()
    }

    # 1. Insert *true* values for Comcast and S&P 500 for the TARGET_YEARS.
    for yr, (c_val, s_val) in TARGET_YEARS.items():
        cur.execute(
            "INSERT INTO cumulative_returns (index_id, year, cumulative_total_return) VALUES (?,?,?);",
            (id_map[COMCAST_CANONICAL_NAME], yr, c_val),
        )
        cur.execute(
            "INSERT INTO cumulative_returns (index_id, year, cumulative_total_return) VALUES (?,?,?);",
            (id_map[SP500_CANONICAL_NAME], yr, s_val),
        )

    # 2. Populate *all* indices (including noise) for ALL_YEARS with filler data.
    for idx_name, idx_id in id_map.items():
        # If Comcast or S&P 500, we already inserted 2011-2015; still fill other years.
        previous = 100.0
        for yr in ALL_YEARS:
            # Skip if already present
            exists = cur.execute(
                "SELECT 1 FROM cumulative_returns WHERE index_id=? AND year=?;",
                (idx_id, yr),
            ).fetchone()
            if exists:
                # Update base for next random walk step
                previous = cur.execute(
                    "SELECT cumulative_total_return FROM cumulative_returns WHERE index_id=? AND year=?;",
                    (idx_id, yr),
                ).fetchone()[0]
                continue

            previous = random_walk(previous)
            cur.execute(
                "INSERT INTO cumulative_returns (index_id, year, cumulative_total_return) VALUES (?,?,?);",
                (idx_id, yr, round(previous, 2)),
            )



def insert_economic_events(cur, num_events: int = 50):
    start_date = date(2008, 1, 1)
    for _ in range(num_events):
        delta_days = random.randint(0, 365 * 12)  # up to ~12 years
        event_date = start_date + timedelta(days=delta_days)
        description = random.choice(
            [
                "GDP report released",
                "Federal Reserve meeting",
                "Unexpected inflation reading",
                "Trade policy announcement",
                "Major tech IPO",
            ]
        )
        impact = round(random.uniform(-3, 3), 2)
        cur.execute(
            "INSERT INTO economic_events (event_date, description, impact_score) VALUES (?,?,?);",
            (event_date.isoformat(), description, impact),
        )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def build_database(db_path: str):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    build_schema(cur)
    insert_indices_and_aliases(cur)
    insert_cumulative_returns(cur)
    insert_economic_events(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    random.seed(42)  # reproducibility
    build_database(args.output)
    print(f"Augmented synthetic database written to {args.output}")


if __name__ == "__main__":
    main()
