import argparse
import sqlite3
import random

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a richer (and deliberately noisier) SQLite database that still contains
all the information required to answer the question:
    "What percentage of total consolidated revenues was GFS segment in 2017?"

Compared with the minimal database from step-2, this augmented version:
  • Normalises the data across several tables (segments, aliases, financials, totals).
  • Adds extra segments, aliases and years that are irrelevant to the question – a
    common source of distraction for an agentic model.
  • Leaves the correct 2017 figures for the GFS segment (4138) and the total
    consolidated revenues (9123) intact so the answer (≈45 %) can still be derived.

The script is idempotent: re-running it will recreate the schema from scratch.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _exec(cur, stmt, params=None):
    cur.execute(stmt, params or ())


def _create_schema(cur):
    # Drop existing objects (makes debugging easier)
    _exec(cur, "DROP TABLE IF EXISTS segment_aliases")
    _exec(cur, "DROP TABLE IF EXISTS financials")
    _exec(cur, "DROP TABLE IF EXISTS totals")
    _exec(cur, "DROP TABLE IF EXISTS segments")

    # Core dimension table
    _exec(
        cur,
        """
        CREATE TABLE segments (
            segment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            category    TEXT DEFAULT 'reporting'
        )
        """,
    )

    # Optional aliases – used to complicate look-ups
    _exec(
        cur,
        """
        CREATE TABLE segment_aliases (
            alias       TEXT PRIMARY KEY,
            segment_id  INTEGER NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        )
        """,
    )

    # Fact table holding the actual figures (in millions)
    _exec(
        cur,
        """
        CREATE TABLE financials (
            segment_id  INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            revenue_mn  REAL    NOT NULL,
            PRIMARY KEY (segment_id, year),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        )
        """,
    )

    # Total consolidated revenues per year – stored separately on purpose
    _exec(
        cur,
        """
        CREATE TABLE totals (
            year        INTEGER PRIMARY KEY,
            total_mn    REAL NOT NULL
        )
        """,
    )


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def _insert_segments_and_aliases(cur):
    """Populate segments and their respective aliases."""
    segments = [
        ("ifs", "core"),
        ("gfs", "core"),
        ("corporate_and_other", "core"),
        ("emerging_payments", "experimental"),   # noise
        ("legacy_services", "legacy"),           # noise
    ]

    cur.executemany("INSERT INTO segments(name, category) VALUES(?, ?)", segments)

    # Fetch generated IDs for alias mapping
    cur.execute("SELECT segment_id, name FROM segments")
    id_name_map = {name: seg_id for seg_id, name in cur.fetchall()}

    aliases = [
        ("ifs", id_name_map["ifs"]),
        ("integrated financial solutions", id_name_map["ifs"]),
        ("gfs", id_name_map["gfs"]),
        ("global financial solutions", id_name_map["gfs"]),
        ("corporate & other", id_name_map["corporate_and_other"]),
        # decoy aliases below
        ("innovation hub", id_name_map["emerging_payments"]),
        ("legacy ops", id_name_map["legacy_services"]),
    ]
    cur.executemany("INSERT INTO segment_aliases(alias, segment_id) VALUES(?, ?)", aliases)


def _insert_financials(cur):
    """Populate the financials table with both useful and distracting rows."""
    # Helper: retrieve segment IDs first
    cur.execute("SELECT segment_id, name FROM segments")
    seg_id = {name: sid for sid, name in cur.fetchall()}

    # Required core numbers (in millions)
    core_rows = [
        (seg_id["ifs"], 2017, 4630),
        (seg_id["gfs"], 2017, 4138),
        (seg_id["corporate_and_other"], 2017, 355),
        # older years – still accurate but irrelevant for the answer
        (seg_id["gfs"], 2016, 4250),
        (seg_id["gfs"], 2015, 2361),
    ]

    cur.executemany(
        "INSERT INTO financials(segment_id, year, revenue_mn) VALUES(?, ?, ?)",
        core_rows,
    )

    # Insert distracting noise for extra segments and years
    noise_years = [2017, 2018, 2019]
    for name in ["emerging_payments", "legacy_services"]:
        for yr in noise_years:
            rnd_val = random.uniform(100, 900)  # completely irrelevant magnitudes
            cur.execute(
                "INSERT INTO financials(segment_id, year, revenue_mn) VALUES(?, ?, ?)",
                (seg_id[name], yr, rnd_val),
            )


def _insert_totals(cur):
    """Insert consolidated totals per year (only 2015-2019 for realism)."""
    totals = [
        (2015, 6596),
        (2016, 9241),
        (2017, 9123),  # pivotal number for the answer
        (2018, 9500 + random.uniform(-200, 200)),  # irrelevant
        (2019, 9800 + random.uniform(-200, 200)),  # irrelevant
    ]
    cur.executemany("INSERT INTO totals(year, total_mn) VALUES(?, ?)", totals)


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def build_augmented_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Schema & data
    _create_schema(cur)
    _insert_segments_and_aliases(cur)
    _insert_financials(cur)
    _insert_totals(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Where to save the augmented SQLite database",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()
