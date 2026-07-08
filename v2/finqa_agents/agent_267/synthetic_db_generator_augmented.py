import argparse
import sqlite3
from pathlib import Path

"""
This augmented synthetic-database generator builds on top of the simple
version created earlier but introduces extra tables, relationships and
irrelevant / potentially misleading data so that the reasoning path for an
agent becomes longer and more complex.

Tables created
==============
1. strategic_merchandise_unit
      unit_id INTEGER  PK
      unit_name TEXT   UNIQUE NOT NULL

2. fiscal_year
      year_id INTEGER  PK
      year    INTEGER  UNIQUE NOT NULL   -- e.g. 2018
      description TEXT                -- free-text, not required for the task

3. sales_channel               -- completely irrelevant to the final answer
      channel_id INTEGER  PK
      channel_name TEXT  UNIQUE NOT NULL   -- e.g. "online", "in-store"

4. unit_sales_percentage       -- **relevant** table, core facts live here
      unit_id     INTEGER  NOT NULL  FK → strategic_merchandise_unit(unit_id)
      year_id     INTEGER  NOT NULL  FK → fiscal_year(year_id)
      percentage  REAL     NOT NULL
      PRIMARY KEY (unit_id, year_id)

5. unit_sales_channel_pct      -- breakdown by channel (decoy)
      unit_id     INTEGER NOT NULL
      year_id     INTEGER NOT NULL
      channel_id  INTEGER NOT NULL
      percentage  REAL    NOT NULL
      PRIMARY KEY (unit_id, year_id, channel_id)

The *only* numbers actually required to answer the question are located in
`unit_sales_percentage` for fiscal-year 2018 and units "grocery" and
"health and wellness".  Everything else is noise.
"""

# ---------------------------------------------------------------------------
# Synthetic data definition
# ---------------------------------------------------------------------------
UNITS = [
    ("grocery",),
    ("health and wellness",),
    ("general merchandise",),
    ("electronics",),           # extra, irrelevant
]

FISCAL_YEARS = [
    (2016, "FY 2016 (Feb-2015 → Jan-2016)"),
    (2017, "FY 2017 (Feb-2016 → Jan-2017)"),
    (2018, "FY 2018 (Feb-2017 → Jan-2018)"),
    (2019, "FY 2019 (Feb-2018 → Jan-2019)"),  # extra, irrelevant
]

# sales percentages at the strategic-unit granularity -----------------------
UNIT_SALES_PCT = [
    # year 2018 – the *relevant* rows
    ("grocery",               2018, 56.0),
    ("health and wellness",    2018, 11.0),
    ("general merchandise",    2018, 33.0),

    # older years (noise)
    ("grocery",               2017, 56.0),
    ("health and wellness",    2017, 11.0),
    ("general merchandise",    2017, 33.0),

    ("grocery",               2016, 56.0),
    ("health and wellness",    2016, 11.0),
    ("general merchandise",    2016, 33.0),

    # future year (noise that purposely breaks the pattern)
    ("grocery",               2019, 54.5),  # changed to mislead
    ("health and wellness",    2019, 12.8),
    ("general merchandise",    2019, 32.7),
]

# channel breakdown – purely decoy data ------------------------------------
SALES_CHANNELS = [
    ("in-store",),
    ("online",),
]

CHANNEL_BREAKDOWN = []
for unit_name, year, total_pct in UNIT_SALES_PCT:
    # naïve split: 85% in-store, 15% online (rounded to 1 decimal)
    in_store_pct = round(total_pct * 0.85, 1)
    online_pct   = round(total_pct - in_store_pct, 1)
    CHANNEL_BREAKDOWN.append((unit_name, year, "in-store", in_store_pct))
    CHANNEL_BREAKDOWN.append((unit_name, year, "online",   online_pct))


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def build_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable FK constraints
    cur.execute("PRAGMA foreign_keys = ON;")

    # ---------------------------------------------------------------------
    # Create tables
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE strategic_merchandise_unit (
            unit_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_name TEXT NOT NULL UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE fiscal_year (
            year_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            year       INTEGER NOT NULL UNIQUE,
            description TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE sales_channel (
            channel_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            channel_name TEXT NOT NULL UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE unit_sales_percentage (
            unit_id    INTEGER NOT NULL,
            year_id    INTEGER NOT NULL,
            percentage REAL    NOT NULL,
            PRIMARY KEY (unit_id, year_id),
            FOREIGN KEY (unit_id) REFERENCES strategic_merchandise_unit(unit_id) ON DELETE CASCADE,
            FOREIGN KEY (year_id) REFERENCES fiscal_year(year_id)            ON DELETE CASCADE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE unit_sales_channel_pct (
            unit_id    INTEGER NOT NULL,
            year_id    INTEGER NOT NULL,
            channel_id INTEGER NOT NULL,
            percentage REAL    NOT NULL,
            PRIMARY KEY (unit_id, year_id, channel_id),
            FOREIGN KEY (unit_id)    REFERENCES strategic_merchandise_unit(unit_id) ON DELETE CASCADE,
            FOREIGN KEY (year_id)    REFERENCES fiscal_year(year_id)            ON DELETE CASCADE,
            FOREIGN KEY (channel_id) REFERENCES sales_channel(channel_id)       ON DELETE CASCADE
        )
        """
    )

    # ---------------------------------------------------------------------
    # Populate lookup tables
    # ---------------------------------------------------------------------
    cur.executemany("INSERT INTO strategic_merchandise_unit (unit_name) VALUES (?)", UNITS)
    cur.executemany("INSERT INTO fiscal_year (year, description) VALUES (?, ?)", FISCAL_YEARS)
    cur.executemany("INSERT INTO sales_channel (channel_name) VALUES (?)", SALES_CHANNELS)

    # Map textual names/years to generated IDs for FK inserts --------------
    unit_name_to_id = {row[0]: row[1] for row in cur.execute("SELECT unit_name, unit_id FROM strategic_merchandise_unit")}
    year_to_id = {row[0]: row[1] for row in cur.execute("SELECT year, year_id FROM fiscal_year")}
    channel_to_id = {row[0]: row[1] for row in cur.execute("SELECT channel_name, channel_id FROM sales_channel")}

    # Insert into unit_sales_percentage
    sales_rows = [
        (unit_name_to_id[u], year_to_id[y], pct) for u, y, pct in UNIT_SALES_PCT
    ]
    cur.executemany(
        "INSERT INTO unit_sales_percentage (unit_id, year_id, percentage) VALUES (?,?,?)",
        sales_rows,
    )

    # Insert channel breakdown (decoy data)
    channel_rows = [
        (
            unit_name_to_id[unit],
            year_to_id[yr],
            channel_to_id[ch],
            pct,
        )
        for unit, yr, ch, pct in CHANNEL_BREAKDOWN
    ]
    cur.executemany(
        "INSERT INTO unit_sales_channel_pct (unit_id, year_id, channel_id, percentage) VALUES (?,?,?,?)",
        channel_rows,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented sqlite database should be created (will overwrite any existing file)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
