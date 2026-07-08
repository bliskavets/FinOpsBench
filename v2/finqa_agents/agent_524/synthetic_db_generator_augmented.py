import argparse
import os
import random
import sqlite3
from typing import List

"""
This augmented database generator builds on the minimal version created in
synthetic_db_generator.py.  It introduces additional tables, extra rows
(unrelated or only tangentially-related to the final calculation), and a more
granular representation of capacity additions.  The goal is to increase the
search space and create a multi-hop reasoning requirement for an agent while
still keeping the correct answer derivable.

Schema (augmented)
------------------
1. fleet_stats
   year_end        INTEGER  PRIMARY KEY
   total_berths    INTEGER  NOT NULL

2. ship_deliveries         -- *granular* view of future capacity additions
   id              INTEGER  PRIMARY KEY AUTOINCREMENT
   delivery_year   INTEGER  NOT NULL     -- calendar year the ship joins the fleet
   ship_name       TEXT     NOT NULL
   additional_berths INTEGER NOT NULL    -- incremental berths contributed

3. ship_scrappings        -- capacity reductions (noise / distraction)
   id              INTEGER  PRIMARY KEY AUTOINCREMENT
   scrap_year      INTEGER  NOT NULL
   ship_name       TEXT     NOT NULL
   berths_removed  INTEGER  NOT NULL

4. company_ownership      -- unrelated corporate data (pure noise)
   id              INTEGER  PRIMARY KEY AUTOINCREMENT
   company_name    TEXT     NOT NULL
   parent_company  TEXT     NOT NULL
   ownership_pct   REAL     NOT NULL

Only a subset of the data is required to compute the final answer, but the
presence of additional tables and off-period rows raises the complexity for an
agent that naïvely scans the DB.
"""

###############################################################################
# Helper functions
###############################################################################

def _populate_fleet_stats(cur: sqlite3.Cursor) -> None:
    # Historical totals (only 2013 is *necessary* but we add more years)
    records = [
        (2010, 400_000),
        (2011, 410_000),
        (2012, 425_000),
        (2013, 436_000),  # <-- baseline year for our calculation
    ]
    cur.executemany(
        "INSERT INTO fleet_stats (year_end, total_berths) VALUES (?, ?);",
        records,
    )


def _populate_ship_deliveries(cur: sqlite3.Cursor) -> None:
    """Insert 26 ship deliveries over 2014-2018 summing to 71,000 berths + noise."""

    # Core list: 25 ships @ 2,700 berths + 1 ship @ 3,500 berths  => 71,000
    capacities: List[int] = [2_700] * 25 + [3_500]
    random.shuffle(capacities)  # shuffle for realism

    # Distribute (roughly) 26 ships across 2014-2018
    years_cycle = [2014, 2015, 2016, 2017, 2018]
    delivery_rows = []
    for idx, berths in enumerate(capacities):
        year = years_cycle[idx % len(years_cycle)]
        ship_name = f"Project-{idx + 1:02d}"
        delivery_rows.append((year, ship_name, berths))

    # Some *decoy* deliveries outside the 2014-2018 window (noise)
    decoy_deliveries = [
        (2013, "Legacy-Refit-01", 1800),
        (2019, "NextGen-XL", 4500),
        (2020, "Future-Concept", 4100),
    ]

    cur.executemany(
        "INSERT INTO ship_deliveries (delivery_year, ship_name, additional_berths) "
        "VALUES (?, ?, ?);",
        delivery_rows + decoy_deliveries,
    )


def _populate_ship_scrappings(cur: sqlite3.Cursor) -> None:
    # Scrappings mostly outside 2014-2018 (to avoid impacting calculation)
    rows = [
        (2011, "Old-Timer-I", 1500),
        (2013, "Old-Timer-II", 1600),
        (2019, "Aging-Star", 2000),
    ]
    cur.executemany(
        "INSERT INTO ship_scrappings (scrap_year, ship_name, berths_removed) "
        "VALUES (?, ?, ?);",
        rows,
    )


def _populate_company_ownership(cur: sqlite3.Cursor) -> None:
    # Purely decorative—has nothing to do with berth math
    ownership_rows = [
        ("Pullmantur", "RCL", 81.0),
        ("TUI Cruises", "RCL/TUI AG JV", 50.0),
        ("CDF Croisières de France", "RCL", 100.0),
    ]
    cur.executemany(
        "INSERT INTO company_ownership (company_name, parent_company, ownership_pct) "
        "VALUES (?, ?, ?);",
        ownership_rows,
    )

###############################################################################
# Main DB builder
###############################################################################

def build_augmented_database(db_path: str) -> None:
    # Fresh start each time to ensure deterministic contents
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE fleet_stats (
            year_end INTEGER PRIMARY KEY,
            total_berths INTEGER NOT NULL
        );

        CREATE TABLE ship_deliveries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            delivery_year INTEGER NOT NULL,
            ship_name TEXT NOT NULL,
            additional_berths INTEGER NOT NULL
        );

        CREATE TABLE ship_scrappings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scrap_year INTEGER NOT NULL,
            ship_name TEXT NOT NULL,
            berths_removed INTEGER NOT NULL
        );

        CREATE TABLE company_ownership (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            parent_company TEXT NOT NULL,
            ownership_pct REAL NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate tables
    # ------------------------------------------------------------------
    _populate_fleet_stats(cur)
    _populate_ship_deliveries(cur)
    _populate_ship_scrappings(cur)
    _populate_company_ownership(cur)

    conn.commit()
    conn.close()

###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    build_augmented_database(args.output)


if __name__ == "__main__":
    main()
