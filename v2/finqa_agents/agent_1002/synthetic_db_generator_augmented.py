import argparse
import sqlite3
from datetime import datetime

"""
This augmented DB generator intentionally splits information required to answer
our target question across multiple tables so that an agent will have to follow
at least one extra hop (JOIN) to retrieve the final numbers.

Schema overview
===============
1. segments
   - id            INTEGER PRIMARY KEY
   - name          TEXT UNIQUE NOT NULL

2. acquisitions
   - id            INTEGER PRIMARY KEY
   - segment_id    INTEGER  -- FK -> segments.id
   - target        TEXT
   - acquisition_date TEXT  -- ISO-8601 date string
   - FOREIGN KEY(segment_id) REFERENCES segments(id)

3. acquisition_financials
   - id            INTEGER PRIMARY KEY
   - acquisition_id INTEGER   -- FK -> acquisitions.id
   - metric        TEXT       -- e.g. "purchase_price", "net_tangible_assets"
   - value_million REAL       -- value expressed in millions of USD
   - FOREIGN KEY(acquisition_id) REFERENCES acquisitions(id)

4. distracting_metrics (makes environment noisier; not needed for answer)
   - id            INTEGER PRIMARY KEY
   - acquisition_id INTEGER
   - metric        TEXT
   - value         REAL

The key figures for the 2005-12-20 CorpHealth deal are stored only in
`acquisition_financials`, *not* in the `acquisitions` table itself, so an agent
will have to fetch them there.

Several other acquisitions and metrics are inserted to increase complexity.
"""

###############################################################################
# Helper functions                                                             #
###############################################################################


def _drop_existing_tables(conn):
    cur = conn.cursor()
    cur.executescript(
        """
        DROP TABLE IF EXISTS distracting_metrics;
        DROP TABLE IF EXISTS acquisition_financials;
        DROP TABLE IF EXISTS acquisitions;
        DROP TABLE IF EXISTS segments;
        """
    )
    conn.commit()


def _create_tables(conn):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE segments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE acquisitions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            target TEXT NOT NULL,
            acquisition_date TEXT NOT NULL,
            FOREIGN KEY(segment_id) REFERENCES segments(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE acquisition_financials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value_million REAL NOT NULL,
            FOREIGN KEY(acquisition_id) REFERENCES acquisitions(id)
        );
        """
    )

    # purely noisy table
    cur.execute(
        """
        CREATE TABLE distracting_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL,
            FOREIGN KEY(acquisition_id) REFERENCES acquisitions(id)
        );
        """
    )
    conn.commit()


def _insert_segments(conn):
    cur = conn.cursor()
    segments = [
        ("Commercial",),
        ("Government",),
        ("International",),
    ]
    cur.executemany("INSERT INTO segments(name) VALUES (?)", segments)
    conn.commit()

    # Map back to IDs for convenience
    cur.execute("SELECT id, name FROM segments")
    return {name: seg_id for seg_id, name in cur.fetchall()}


def _insert_acquisitions_and_financials(conn, seg_map):
    cur = conn.cursor()

    acquisitions = [
        # (segment_name, target, date ISO)
        ("Commercial", "CorpHealth", "2005-12-20"),
        ("Government", "CarePlus", "2005-02-16"),
        ("Commercial", "CHA Health", "2006-01-15"),
        ("International", "GlobalMed", "2004-09-30"),  # distractor
    ]

    for seg_name, target, date_str in acquisitions:
        # Validate date format (sanity)
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError as e:
            raise ValueError(f"Bad date format for acquisition {target}: {date_str}") from e

        cur.execute(
            "INSERT INTO acquisitions(segment_id, target, acquisition_date) VALUES (?,?,?)",
            (seg_map[seg_name], target, date_str),
        )

    conn.commit()

    # Fetch acquisition ids we just inserted
    cur.execute("SELECT id, target FROM acquisitions")
    id_lookup = {target: acq_id for acq_id, target in cur.fetchall()}

    # Insert key financial metrics **ONLY** in acquisition_financials
    financial_metrics = [
        # target, metric, value_million
        ("CorpHealth", "purchase_price", 54.2),
        ("CorpHealth", "net_tangible_assets", 6.0),

        ("CarePlus", "purchase_price", 444.9),
        ("CarePlus", "net_tangible_assets", 53.292),

        ("CHA Health", "purchase_price", 60.0),
        # net tangible assets intentionally missing (still under valuation)

        # lots of noise for GlobalMed
        ("GlobalMed", "purchase_price", 210.5),
        ("GlobalMed", "net_tangible_assets", 115.4),
    ]

    cur.executemany(
        """
        INSERT INTO acquisition_financials(acquisition_id, metric, value_million)
        VALUES (?,?,?)
        """,
        [(id_lookup[t], m, v) for t, m, v in financial_metrics],
    )

    # Insert distracting metrics for extra difficulty
    noise = [
        ("CorpHealth", "goodwill", 42.8),
        ("CarePlus", "intangibles", 8.6),
        ("GlobalMed", "customer_contracts", 33.3),
    ]
    cur.executemany(
        "INSERT INTO distracting_metrics(acquisition_id, metric, value) VALUES (?,?,?)",
        [(id_lookup[t], m, v) for t, m, v in noise],
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created/overwritten (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        _drop_existing_tables(conn)
        _create_tables(conn)
        seg_map = _insert_segments(conn)
        _insert_acquisitions_and_financials(conn, seg_map)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
