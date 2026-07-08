import argparse
import os
import sqlite3
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This script writes a *richer* SQLite database than the minimal version that
already exists in `synthetic_db_generator.py`.  The goal is to create a more
realistic (and therefore harder to navigate) schema while **preserving** the
information required to answer the question:

    "what percentage of total doors is the europe geography?"

Key design choices for the augmented DB:

1.  The simple single-table design is expanded into three core tables plus a
    handful of decoy tables/rows that are *irrelevant* to the final answer but
    plausible in a real finance / retail setting.

       • geography        – master list of geographies (some redundant / nested)
       • channel          – distribution channels (department, specialty, …)
       • door_stats       – facts table, one row per geography / channel / year

2.  We keep an *explicit* aggregated row for geography **"total"** and channel
    **"aggregate"** to provide a shortcut that smart agents *might* exploit, but
    they could also obtain the total by summing individual rows – multiple
    solution paths exist.

3.  Additional geographies, years and channels introduce noise so that a naïve
    agent has to reason carefully about *which* rows to query.

Running the script will (re-)create an SQLite file at the path provided via
`--output` (default: ``synthetic_finance.db``).
"""

###########################################################################
# Helper functions                                                         #
###########################################################################

def _create_schema(cursor: sqlite3.Cursor):
    """Create all tables required for the augmented schema."""

    cursor.executescript(
        """
        -- core dimension tables
        CREATE TABLE geography (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT    NOT NULL UNIQUE,
            parent  INTEGER REFERENCES geography(id)  -- allows nesting (unused)
        );

        CREATE TABLE channel (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        -- fact table
        CREATE TABLE door_stats (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            geography_id INTEGER NOT NULL REFERENCES geography(id),
            channel_id   INTEGER NOT NULL REFERENCES channel(id),
            year         INTEGER NOT NULL,
            doors        INTEGER NOT NULL,
            UNIQUE (geography_id, channel_id, year)
        );

        -- completely irrelevant (noise) tables
        CREATE TABLE sales_figures (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            geography_id INTEGER NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            revenue_usd  REAL NOT NULL,
            FOREIGN KEY (geography_id) REFERENCES geography(id)
        );
        """
    )


def _insert_dimension_rows(cursor: sqlite3.Cursor) -> Tuple[Dict[str, int], Dict[str, int]]:
    """Populate geography & channel tables and return dicts mapping name→id."""

    geographies: List[str] = [
        # primary ones from the scenario
        "united states and canada",
        "europe",
        "asia",
        # decoys / extra granularity
        "united states",
        "canada",
        "south america",
        "africa",
        # aggregated convenience row
        "total",
    ]

    channels: List[str] = [
        "department_store",
        "specialty_store",
        "outlet",
        "online",
        # aggregated convenience channel (to store *already* summed figures)
        "aggregate",
    ]

    cursor.executemany(
        "INSERT INTO geography (name) VALUES (?);",
        [(g,) for g in geographies],
    )
    cursor.executemany(
        "INSERT INTO channel (name) VALUES (?);",
        [(c,) for c in channels],
    )

    # Build lookup dictionaries so we can reference IDs easily afterwards
    geo_map = {
        name: geo_id for geo_id, name in cursor.execute("SELECT id, name FROM geography;")
    }
    chan_map = {
        name: chan_id for chan_id, name in cursor.execute("SELECT id, name FROM channel;")
    }
    return geo_map, chan_map


def _insert_fact_rows(cursor: sqlite3.Cursor, geo_map: Dict[str, int], chan_map: Dict[str, int]):
    """Insert door statistics for multiple years, channels and geographies."""

    # Helper for cleaner code below
    def add(geo: str, chan: str, year: int, doors: int):
        cursor.execute(
            "INSERT INTO door_stats (geography_id, channel_id, year, doors) VALUES (?, ?, ?, ?);",
            (geo_map[geo], chan_map[chan], year, doors),
        )

    ############################################################################
    #  Primary data for **fiscal year 2011** – matches the original scenario   #
    ############################################################################
    primary_year = 2011

    # numbers split across channels – their *sums* equal the scenario totals
    channel_breakdown = {
        "united states and canada": {
            "department_store": 3500,
            "specialty_store": 2000,
            "outlet": 300,
            "online": 143,
        },
        "europe": {
            "department_store": 2500,
            "specialty_store": 1100,
            "outlet": 219,
            "online": 100,
        },
        "asia": {
            "department_store": 60,
            "specialty_store": 20,
            "outlet": 10,
            "online": 3,
        },
        # noise geographies (not part of the question)
        "south america": {
            "department_store": 400,
            "specialty_store": 150,
            "outlet": 30,
            "online": 20,
        },
        "africa": {
            "department_store": 120,
            "specialty_store": 60,
            "outlet": 10,
            "online": 5,
        },
    }

    # Insert the detailed rows
    for geo, ch_map in channel_breakdown.items():
        for chan, doors in ch_map.items():
            add(geo, chan, primary_year, doors)

    # Insert *aggregate* channel rows for convenience (sum of the above channels)
    for geo, ch_map in channel_breakdown.items():
        total_doors = sum(ch_map.values())
        add(geo, "aggregate", primary_year, total_doors)

    # Insert an overall TOTAL geography row (channel = aggregate)
    overall_total = sum(
        sum(ch_map.values()) for geo, ch_map in channel_breakdown.items() if geo in {"united states and canada", "europe", "asia"}
    )
    # According to scenario this should be 9,955
    assert overall_total == 9955, "Calculated total does not match scenario – check numbers!"
    add("total", "aggregate", primary_year, overall_total)

    ############################################################################
    #  Extra years (decoys)                                                   #
    ############################################################################
    for extra_year in (2010, 2012):
        for geo in ("united states and canada", "europe", "asia", "south america", "africa"):
            # fabricate some values proportional to 2011 but differing slightly
            multiplier = 0.9 if extra_year == 2010 else 1.05
            for chan in ("department_store", "specialty_store", "outlet", "online"):
                base = channel_breakdown[geo][chan]
                add(geo, chan, extra_year, int(base * multiplier))
            # also add aggregate
            total = int(sum(channel_breakdown[geo].values()) * multiplier)
            add(geo, "aggregate", extra_year, total)

    ############################################################################
    #  Irrelevant sales figures (noise table)                                 #
    ############################################################################
    for geo_name in ("united states and canada", "europe", "asia", "south america", "africa"):
        # totally arbitrary numbers
        for year in (2010, 2011, 2012):
            revenue = 1_000_000 * (1 + 0.1 * year % 3)
            cursor.execute(
                "INSERT INTO sales_figures (geography_id, fiscal_year, revenue_usd) VALUES (?, ?, ?);",
                (geo_map[geo_name], year, revenue),
            )


def create_augmented_db(path: str):
    """Create (or replace) the SQLite database at *path* with the augmented schema."""

    # Ensure idempotency – remove existing file first
    if os.path.exists(path):
        os.remove(path)

    with sqlite3.connect(path) as con:
        cur = con.cursor()
        _create_schema(cur)
        geo_map, chan_map = _insert_dimension_rows(cur)
        _insert_fact_rows(cur, geo_map, chan_map)
        con.commit()

###########################################################################
# CLI entry-point                                                         #
###########################################################################


def main():
    parser = argparse.ArgumentParser(description="Create the augmented synthetic finance database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written.")
    args = parser.parse_args()

    create_augmented_db(args.output)
    print(f"Augmented synthetic database created at '{args.output}'.")


if __name__ == "__main__":
    main()