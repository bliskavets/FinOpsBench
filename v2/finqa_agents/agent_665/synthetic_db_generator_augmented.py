import argparse
import os
import sqlite3
from datetime import date
import random


"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a richer / more distracting SQLite database than the minimal one that is
strictly necessary to answer the question.  The schema is normalised and the
data set is populated with additional (irrelevant) facts so that an agent has
more opportunities to get lost.  The key facts needed to answer the question
remain present, but they are now hidden behind multiple joins as well as
additional, potentially-confusing rows.

Schema (all keys are composite / foreign-key constrained where appropriate):

    fiscal_years
        year            INTEGER PRIMARY KEY            – e.g. 2018
        start_date      TEXT                           – ISO date string
        end_date        TEXT

    metrics
        metric_id       INTEGER PRIMARY KEY AUTOINCREMENT
        metric_name     TEXT UNIQUE                    – e.g. "segment income"
        unit            TEXT                           – e.g. "million USD"

    segments
        segment_code    TEXT PRIMARY KEY               – e.g. "OVR", "CPK"
        segment_name    TEXT                           – human readable name

    financial_values
        id              INTEGER PRIMARY KEY AUTOINCREMENT
        year            INTEGER                        – FK → fiscal_years.year
        metric_id       INTEGER                        – FK → metrics.metric_id
        segment_code    TEXT                           – FK → segments.segment_code (may be NULL for company-wide totals)
        value           REAL                           – numeric value in the unit defined in *metrics*

Important rows for the task:
    metric_name == "segment income" AND segment_code == "OVR" (overall)
    for years 2016, 2017, 2018.
These contain 1226.2, 1193.5 and 1685.0 respectively.  Everything else is noise.
"""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _execute_script(conn: sqlite3.Connection, script: str):
    """Execute a multi-statement SQL script and commit the transaction."""
    cur = conn.cursor()
    cur.executescript(script)
    conn.commit()


def _seed_random_metrics(conn: sqlite3.Connection):
    """Populate the DB with extra (distracting) metrics and randomised values."""
    cur = conn.cursor()

    extra_metrics = [
        ("operating income", "million USD"),
        ("ebitda", "million USD"),
        ("gross profit", "million USD"),
        ("net sales", "million USD"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO metrics(metric_name, unit) VALUES (?, ?);",
        extra_metrics,
    )
    conn.commit()

    # Fetch metric ids that were just inserted so we can create fake values
    cur.execute("SELECT metric_id, metric_name FROM metrics WHERE metric_name != 'segment income';")
    metric_rows = cur.fetchall()

    # Fiscal years for which we will generate noise
    cur.execute("SELECT year FROM fiscal_years WHERE year BETWEEN 2015 AND 2019;")
    years = [row[0] for row in cur.fetchall()]

    # Segments (including some that do not matter)
    cur.execute("SELECT segment_code FROM segments;")
    segments = [row[0] for row in cur.fetchall()]

    # Generate random values for each combination to clutter the DB
    noise_records = []
    rng = random.Random(42)
    for metric_id, _ in metric_rows:
        for yr in years:
            for seg in segments:
                # Skip the overall segment for net sales to make distribution irregular
                if seg == "OVR" and rng.random() < 0.3:
                    continue
                val = round(rng.uniform(500, 2000), 1)  # meaningless value
                noise_records.append((yr, metric_id, seg, val))

    cur.executemany(
        "INSERT INTO financial_values(year, metric_id, segment_code, value) VALUES (?, ?, ?, ?);",
        noise_records,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Main DB builder
# ---------------------------------------------------------------------------

def build_augmented_db(db_path: str):
    # Start fresh to keep the script idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)

    # Enable FK constraints
    conn.execute("PRAGMA foreign_keys = ON;")

    # ---------------------------------------------------------------------
    # Schema
    # ---------------------------------------------------------------------
    _execute_script(
        conn,
        """
        CREATE TABLE fiscal_years (
            year        INTEGER PRIMARY KEY,
            start_date  TEXT,
            end_date    TEXT
        );

        CREATE TABLE metrics (
            metric_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name TEXT UNIQUE NOT NULL,
            unit        TEXT NOT NULL
        );

        CREATE TABLE segments (
            segment_code TEXT PRIMARY KEY,
            segment_name TEXT NOT NULL
        );

        CREATE TABLE financial_values (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            year         INTEGER NOT NULL,
            metric_id    INTEGER NOT NULL,
            segment_code TEXT,
            value        REAL NOT NULL,
            FOREIGN KEY(year) REFERENCES fiscal_years(year),
            FOREIGN KEY(metric_id) REFERENCES metrics(metric_id),
            FOREIGN KEY(segment_code) REFERENCES segments(segment_code)
        );
        """,
    )

    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Static reference data
    # ---------------------------------------------------------------------
    # Fiscal years 2015-2019 for breadth
    fy_rows = [
        (2015, "2014-10-01", "2015-09-30"),
        (2016, "2015-10-01", "2016-09-30"),
        (2017, "2016-10-01", "2017-09-30"),
        (2018, "2017-10-01", "2018-09-30"),
        (2019, "2018-10-01", "2019-09-30"),
    ]
    cur.executemany("INSERT INTO fiscal_years(year, start_date, end_date) VALUES (?, ?, ?);", fy_rows)

    # Segments – overall plus some red-herrings
    segment_rows = [
        ("OVR", "Overall – Company-wide"),
        ("CPK", "Corrugated Packaging"),
        ("CNP", "Consumer Packaging"),
        ("LAD", "Land & Development"),
    ]
    cur.executemany("INSERT INTO segments(segment_code, segment_name) VALUES (?, ?);", segment_rows)

    # Metrics – include the key one first so we know its id immediately
    cur.execute("INSERT INTO metrics(metric_name, unit) VALUES (?, ?);", ("segment income", "million USD"))
    conn.commit()

    # Retrieve metric_id for the critical metric
    cur.execute("SELECT metric_id FROM metrics WHERE metric_name='segment income';")
    (seg_inc_metric_id,) = cur.fetchone()

    # ---------------------------------------------------------------------
    # Insert the *true* values needed for the answer (segment income, OVR)
    # ---------------------------------------------------------------------
    true_records = [
        (2016, seg_inc_metric_id, "OVR", 1226.2),
        (2017, seg_inc_metric_id, "OVR", 1193.5),
        (2018, seg_inc_metric_id, "OVR", 1685.0),
    ]
    cur.executemany(
        "INSERT INTO financial_values(year, metric_id, segment_code, value) VALUES (?, ?, ?, ?);",
        true_records,
    )
    conn.commit()

    # Add lots of noise so that the DB is significantly more complex
    _seed_random_metrics(conn)

    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)
    print(f"Augmented synthetic database created at {args.output}")