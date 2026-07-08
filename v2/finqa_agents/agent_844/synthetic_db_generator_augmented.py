import argparse
import os
import random
import sqlite3
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
Builds a richer, more convoluted SQLite database that *still* expresses all
facts necessary to answer the question

    "What was the average percent of trading through telecommunication hubs
    for 2008–2010?"

but hides the information behind extra indirections and a generous amount of
irrelevant data so that solving the task requires several hops.

Schema (overview)
=================
1. channels
   id INTEGER PRIMARY KEY AUTOINCREMENT
   name TEXT UNIQUE NOT NULL               e.g. "hub", "floor", ...

2. annual_total_volume                      (one row per year)
   year INTEGER PRIMARY KEY                e.g. 2008
   total_volume REAL NOT NULL              e.g. 1000.0 (contracts, millions, …)

3. annual_channel_volume                    (many-to-many)
   year INTEGER                            FK → annual_total_volume.year
   channel_id INTEGER                      FK → channels.id
   volume REAL NOT NULL                    executed volume for that channel
   PRIMARY KEY (year, channel_id)

Only *by* combining rows of (2) and (3) can one derive the percentage of
trading executed through telecommunication hubs for a given year:

      pct(year) = 100 × channel_volume(year, "hub") / total_volume(year)

To increase complexity, we add:
  • data for 2005-2012, while the answer only requires 2008-2010;
  • extra channels ("floor", "electronic", "offshore") whose volumes are
    irrelevant for the sought percentage but may mislead an uncareful agent.
"""

def _create_schema(cur: sqlite3.Cursor) -> None:
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE channels (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT UNIQUE NOT NULL
        );

        CREATE TABLE annual_total_volume (
            year          INTEGER PRIMARY KEY,
            total_volume  REAL    NOT NULL
        );

        CREATE TABLE annual_channel_volume (
            year        INTEGER NOT NULL,
            channel_id  INTEGER NOT NULL,
            volume      REAL    NOT NULL,
            PRIMARY KEY (year, channel_id),
            FOREIGN KEY (year)       REFERENCES annual_total_volume(year),
            FOREIGN KEY (channel_id) REFERENCES channels(id)
        );
        """
    )


def _insert_reference_data(cur: sqlite3.Cursor) -> Dict[str, int]:
    """Insert the channel names and return a dict {name → id}."""
    channel_names: List[str] = [
        "hub",            # the one that matters
        "floor",          # classic open-outcry
        "electronic",     # non-hub electronic trading
        "offshore",       # completely unrelated
    ]
    cur.executemany("INSERT INTO channels (name) VALUES (?);", [(n,) for n in channel_names])

    cur.execute("SELECT id, name FROM channels;")
    return {name: cid for cid, name in cur.fetchall()}


def _generate_volumes_for_year(total: float, hub_target_pct: float) -> Tuple[float, float, float, float]:
    """Return (hub, floor, electronic, offshore) volumes that add up to *total*.

    Args:
        total:       Total trading volume for the year.
        hub_target_pct: Desired percentage (0-100) of volume routed through hubs.
    Returns:
        Tuple of volumes (hub, floor, electronic, offshore) whose sum == total.
    """
    # Hub volume is constrained to match the desired percentage exactly
    hub_volume: float = round(total * hub_target_pct / 100.0, 1)

    # Randomly allocate the rest among the other channels, keeping some realism
    remaining = total - hub_volume
    floor_volume = round(remaining * random.uniform(0.30, 0.50), 1)
    remaining -= floor_volume
    electronic_volume = round(remaining * random.uniform(0.60, 0.90), 1)
    remaining -= electronic_volume
    offshore_volume = round(max(remaining, 0.0), 1)  # whatever is left (may be 0)

    # Due to rounding, adjust offshore so that all volumes sum to *total*
    correction = total - (hub_volume + floor_volume + electronic_volume + offshore_volume)
    offshore_volume += correction

    return hub_volume, floor_volume, electronic_volume, offshore_volume


def _populate_data(cur: sqlite3.Cursor, channel_ids: Dict[str, int]) -> None:
    """Insert synthetic yearly data for 2005-2012 inclusive."""
    random.seed(42)  # deterministic output so the DB is reproducible

    # Years for which we want *exact* hub percentages
    key_years = {
        2008: 8.0,
        2009: 7.0,
        2010: 8.0,
    }

    # Full range of years; extras are distractors
    years: List[int] = list(range(2005, 2013))

    for year in years:
        # Decide on a total trading volume for that year
        if year in key_years:
            total_volume = 1000.0  # keep arithmetic easy for the key years
        else:
            total_volume = float(random.randrange(900, 1400))

        # Insert total volume
        cur.execute(
            "INSERT INTO annual_total_volume (year, total_volume) VALUES (?, ?);",
            (year, total_volume),
        )

        # Determine per-channel volumes
        hub_pct = key_years.get(year, random.uniform(5.0, 12.0))
        hub, floor, electronic, offshore = _generate_volumes_for_year(total_volume, hub_pct)

        payload = [
            (year, channel_ids["hub"],        hub),
            (year, channel_ids["floor"],      floor),
            (year, channel_ids["electronic"], electronic),
            (year, channel_ids["offshore"],   offshore),
        ]
        cur.executemany(
            "INSERT INTO annual_channel_volume (year, channel_id, volume) VALUES (?, ?, ?);",
            payload,
        )


def build_database(db_path: str) -> None:
    # Make the script idempotent by deleting any existing DB
    if os.path.exists(db_path):
        os.remove(db_path)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        _create_schema(cur)
        channel_ids = _insert_reference_data(cur)
        _populate_data(cur, channel_ids)
        conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database with distractors for the CME scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
