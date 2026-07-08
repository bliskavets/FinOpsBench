import argparse
import os
import sqlite3
from collections import defaultdict

"""
Augmented Synthetic DB Generator (fixed version)
----------------------------------------------
The previous revision failed when the script had already been executed once: the
`undistributed_earnings` table existed – but **with a different column layout**.
Because `CREATE TABLE IF NOT EXISTS` does nothing when a table is already
present, the subsequent `INSERT` statement attempted to use a non-existent
column (`subsidiary_id`).  We fix this by *dropping* the tables first so the
schema is always rebuilt from scratch.

The remainder of the logic (inserting country / subsidiary rows, detailed
undistributed-earnings entries, and the helper `earnings_summary` table) is
unchanged from the intention of the original file.
"""

###############################################################################
# CONSTANT DATA                                                               #
###############################################################################

COUNTRY_ROWS = [
    (1, "United States", 1),
    (2, "Canada", 0),
    (3, "United Kingdom", 0),
    (4, "Germany", 0),
    (5, "Japan", 0),
]

SUBSIDIARY_ROWS = [
    (1, "Snap-on USA Tools", 1, 1),
    (2, "Snap-on Canada Ltd.", 2, 1),
    (3, "Snap-on UK Ltd.", 3, 1),
    (4, "Snap-on Deutschland GmbH", 4, 1),
    (5, "Snap-on Japan KK", 5, 1),
]

# Undistributed earnings for foreign subsidiaries – values sum to scenario
# truth for each year 2010-2012.
_FOREIGN_EARNINGS = {
    # 2010 -> 386.5
    (2, 2010): 90.0,
    (3, 2010): 95.0,
    (4, 2010): 100.0,
    (5, 2010): 101.5,
    # 2011 -> 416.4
    (2, 2011): 97.0,
    (3, 2011): 100.0,
    (4, 2011): 105.0,
    (5, 2011): 114.4,
    # 2012 -> 492.2
    (2, 2012): 110.0,
    (3, 2012): 115.0,
    (4, 2012): 120.0,
    (5, 2012): 147.2,
}

# Domestic (U.S.) subsidiary – distractor rows
_DOMESTIC_EARNINGS = {
    (1, 2010): 50.0,
    (1, 2011): 60.0,
    (1, 2012): 55.0,
}

# Historical noise (2008-2009) – more distractors
_EXTRA_NOISE = {
    (2, 2008): 70.0,
    (3, 2008): 80.0,
    (4, 2008): 75.0,
    (2, 2009): 82.0,
    (3, 2009): 85.0,
    (4, 2009): 88.0,
    (1, 2008): 45.0,
    (1, 2009): 48.0,
}

###############################################################################
# DATABASE BUILD HELPERS                                                      #
###############################################################################

def build_schema(conn: sqlite3.Connection):
    """Drop existing tables (if any) and create fresh schema."""
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = OFF;  -- ensure drops succeed regardless of FK order
        BEGIN;
        DROP TABLE IF EXISTS earnings_summary;
        DROP TABLE IF EXISTS undistributed_earnings;
        DROP TABLE IF EXISTS subsidiaries;
        DROP TABLE IF EXISTS countries;

        CREATE TABLE countries (
            id      INTEGER PRIMARY KEY,
            name    TEXT    NOT NULL,
            is_us   INTEGER NOT NULL
        );

        CREATE TABLE subsidiaries (
            id          INTEGER PRIMARY KEY,
            name        TEXT    NOT NULL,
            country_id  INTEGER NOT NULL REFERENCES countries(id),
            active      INTEGER NOT NULL
        );

        CREATE TABLE undistributed_earnings (
            subsidiary_id    INTEGER NOT NULL REFERENCES subsidiaries(id),
            year             INTEGER NOT NULL,
            earnings_million REAL    NOT NULL,
            PRIMARY KEY (subsidiary_id, year)
        );

        CREATE TABLE earnings_summary (
            year          INTEGER NOT NULL,
            region        TEXT    NOT NULL,   -- 'us' | 'non-us' | etc.
            total_million REAL    NOT NULL,
            PRIMARY KEY (year, region)
        );
        COMMIT;
        PRAGMA foreign_keys = ON;
        """
    )
    conn.commit()


def populate_reference_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany("INSERT INTO countries(id, name, is_us) VALUES (?, ?, ?);", COUNTRY_ROWS)
    cur.executemany(
        "INSERT INTO subsidiaries(id, name, country_id, active) VALUES (?, ?, ?, ?);",
        SUBSIDIARY_ROWS,
    )
    conn.commit()


def populate_earnings(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Raw detail rows
    # ------------------------------------------------------------------
    combined_rows = {}
    combined_rows.update(_FOREIGN_EARNINGS)
    combined_rows.update(_DOMESTIC_EARNINGS)
    combined_rows.update(_EXTRA_NOISE)

    earnings_rows = [ (sid, yr, val) for (sid, yr), val in combined_rows.items() ]
    cur.executemany(
        "INSERT INTO undistributed_earnings(subsidiary_id, year, earnings_million) VALUES (?, ?, ?);",
        earnings_rows,
    )

    # ------------------------------------------------------------------
    # Helper summary table (domestic vs non-us per year)
    # ------------------------------------------------------------------
    totals_by_key = defaultdict(float)  # (year, region) -> total
    for (subsidiary_id, year), amount in combined_rows.items():
        cur.execute(
            "SELECT is_us FROM countries JOIN subsidiaries ON countries.id = subsidiaries.country_id WHERE subsidiaries.id = ?;",
            (subsidiary_id,),
        )
        (is_us,) = cur.fetchone()
        region = "us" if is_us else "non-us"
        totals_by_key[(year, region)] += amount

    summary_rows = [ (yr, rg, total) for (yr, rg), total in totals_by_key.items() ]
    cur.executemany(
        "INSERT INTO earnings_summary(year, region, total_million) VALUES (?, ?, ?);",
        summary_rows,
    )

    conn.commit()


def generate_database(path: str):
    """Public helper to (re)build the SQLite database at *path*."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    conn = sqlite3.connect(path)
    try:
        build_schema(conn)
        populate_reference_tables(conn)
        populate_earnings(conn)
    finally:
        conn.close()


###############################################################################
# CLI                                                                        #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database (fixed).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_database(args.output)


if __name__ == "__main__":
    main()
