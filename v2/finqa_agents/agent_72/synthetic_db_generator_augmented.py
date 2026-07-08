import argparse
import sqlite3
import os
import random

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a *richer* SQLite database (synthetic_finance.db) that stores
financial metric values in a fully-normalised form.  The information
needed to answer the target question is still present, but is now
spread across three tables and mixed with additional, irrelevant data
that acts as noise.

Schema:
    segments(id INTEGER PK, code TEXT UNIQUE, name TEXT)
    metrics(id INTEGER PK, name TEXT UNIQUE)
    finance_values(
        segment_id INTEGER,
        metric_id  INTEGER,
        year       INTEGER,
        value      REAL,
        PRIMARY KEY (segment_id, metric_id, year),
        FOREIGN KEY (segment_id) REFERENCES segments(id),
        FOREIGN KEY (metric_id)  REFERENCES metrics(id)
    )

In addition to the Mission Systems & Training (MST) segment, the DB
contains two decoy segments (Aeronautics – AER; and Missiles & Fire
Control – MFC) as well as several superfluous metrics so that agents
must choose the right path when solving the task.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

SEGMENTS = [
    ("MST", "Mission Systems & Training"),
    ("AER", "Aeronautics"),
    ("MFC", "Missiles & Fire Control"),
]

METRICS = [
    "net_sales",
    "operating_profit",
    "operating_margin",
    "backlog_year_end",
    "research_expense",   # not needed → distractor
]

# Helper – quickly fetch index in a list
_index = lambda seq, value: seq.index(value)


def _mst_data():
    """Return finance rows for MST 2010-2014.  Values other than the two
    operating-profit figures that matter are made-up but plausible."""

    # year : (net_sales, operating_profit, operating_margin, backlog, R&D)
    raw = {
        2010: (7443, 713, 9.6, 10600, 410),
        2011: (7132, 645, 9.0, 10500, 430),
        2012: (7579, 737, 9.7, 10700, 450),  # <- target years
        2013: (7600, 750, 9.9, 10850, 455),
        2014: (7700, 755, 9.8, 10910, 460),
    }
    rows = []
    seg_id = _index([c for c, _ in SEGMENTS], "MST") + 1  # 1-based PK ids
    for yr, vals in raw.items():
        for metric_name, value in zip(METRICS, vals):
            rows.append((seg_id, _index(METRICS, metric_name) + 1, yr, value))
    return rows


def _random_rows_for_other_segments():
    rows = []
    for seg_code in ("AER", "MFC"):
        seg_id = _index([c for c, _ in SEGMENTS], seg_code) + 1
        for year in range(2009, 2015):
            for metric_name in METRICS:
                # Generate semi-random yet reasonable numbers so that the
                # DB looks realistic.
                base = random.uniform(5000, 15000)
                if metric_name == "operating_profit":
                    value = round(base * random.uniform(0.05, 0.15))
                elif metric_name == "operating_margin":
                    value = round(random.uniform(6, 12), 1)
                else:
                    value = round(base, 2)
                rows.append((seg_id, _index(METRICS, metric_name) + 1, year, value))
    return rows


def create_connection(path: str):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    return sqlite3.connect(path)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS segments(
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS metrics(
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS finance_values(
            segment_id INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            value      REAL,
            PRIMARY KEY (segment_id, metric_id, year),
            FOREIGN KEY (segment_id) REFERENCES segments(id),
            FOREIGN KEY (metric_id)  REFERENCES metrics(id)
        );
        """
    )
    conn.commit()


def populate(conn: sqlite3.Connection):
    cur = conn.cursor()

    # insert segments
    cur.executemany("INSERT OR IGNORE INTO segments(code, name) VALUES (?, ?);", SEGMENTS)

    # insert metrics
    cur.executemany("INSERT OR IGNORE INTO metrics(name) VALUES (?);", [(m,) for m in METRICS])

    # insert finance rows
    all_rows = _mst_data() + _random_rows_for_other_segments()
    cur.executemany(
        """
        INSERT OR REPLACE INTO finance_values(segment_id, metric_id, year, value)
        VALUES (?, ?, ?, ?);
        """,
        all_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the synthetic SQLite DB will be stored",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    create_schema(conn)
    populate(conn)
    conn.close()


if __name__ == "__main__":
    main()
