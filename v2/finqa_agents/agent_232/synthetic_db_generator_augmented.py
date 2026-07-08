import argparse
import sqlite3
from datetime import datetime, timedelta
import random

"""
Synthetic Database Generator (Augmented Version)
==============================================

Goal
----
Produce a significantly more complex SQLite schema than in the base
version while **preserving** the ability to obtain the answer to the
question:
    "What is the net change in net revenue during 2016?"

Design Choices
--------------
1.  Revenue is now stored **per business segment** and **per metric**
    so the agent has to identify the correct segment (``Entergy
    Wholesale Commodities``) **and** the correct metric (``net_revenue``).
2.  Irrelevant metrics (e.g. ``operating_income``) and extra
    segments (``Entergy Texas`` etc.) are inserted as *decoys*.
3.  Multiple years (2013-2020) are populated to lengthen the search
    space.
4.  A separate currency look-up table is added although all revenue is
    denominated in USD; it exists purely to add noise.

Schema
------
segments
    id              INTEGER PRIMARY KEY
    name            TEXT UNIQUE NOT NULL

metrics
    id              INTEGER PRIMARY KEY
    name            TEXT UNIQUE NOT NULL      -- e.g. "net_revenue"

segment_metrics
    segment_id      INTEGER REFERENCES segments(id)
    metric_id       INTEGER REFERENCES metrics(id)
    year            INTEGER                   -- fiscal year
    amount_millions INTEGER                   -- stored in millions USD
    PRIMARY KEY (segment_id, metric_id, year)

currencies  -- **irrelevant** for the current task
    code            TEXT PRIMARY KEY          -- e.g. "USD"
    symbol          TEXT                      -- e.g. "$"
    name            TEXT

All tables are created even though only a subset is needed for the
question.  The final answer is still obtainable by the combination of
rows:
    • Segment  = "Entergy Wholesale Commodities"
    • Metric   = "net_revenue"
    • Year 2015 = 1666  (millions)
    • Year 2016 = 1542  (millions)

Net change = 1542 – 1666 = –124 (millions).
"""


SEGMENTS = [
    "Entergy Wholesale Commodities",  # <-- Relevant segment
    "Entergy Louisiana",
    "Entergy Texas",
    "Entergy Arkansas",
    "Entergy New Orleans",
]

METRICS = [
    "net_revenue",            # <-- Relevant metric
    "operating_income",
    "total_assets",
    "ebitda",
]

# True numbers for the RELEVANT rows (only two are critical)
TRUE_NET_REVENUE = {
    2015: 1666,
    2016: 1542,
}

# Years that will be stuffed with decoy numbers
EXTRA_YEARS = [2013, 2014, 2017, 2018, 2019, 2020]


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys = ON;")

    # Drop if exists (idempotency)
    cur.executescript(
        """
        DROP TABLE IF EXISTS segment_metrics;
        DROP TABLE IF EXISTS segments;
        DROP TABLE IF EXISTS metrics;
        DROP TABLE IF EXISTS currencies;
        """
    )

    cur.execute(
        """
        CREATE TABLE segments (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE metrics (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE segment_metrics (
            segment_id INTEGER,
            metric_id  INTEGER,
            year       INTEGER,
            amount_millions INTEGER,
            PRIMARY KEY (segment_id, metric_id, year),
            FOREIGN KEY (segment_id) REFERENCES segments(id),
            FOREIGN KEY (metric_id)  REFERENCES metrics(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE currencies (
            code TEXT PRIMARY KEY,
            symbol TEXT,
            name TEXT
        );
        """
    )

    conn.commit()


def populate_reference_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany("INSERT INTO segments (name) VALUES (?);", [(s,) for s in SEGMENTS])
    cur.executemany("INSERT INTO metrics (name) VALUES (?);", [(m,) for m in METRICS])

    # Some irrelevant currency rows
    cur.executemany(
        "INSERT INTO currencies (code, symbol, name) VALUES (?, ?, ?);",
        [
            ("USD", "$", "United States Dollar"),
            ("EUR", "€", "Euro"),
            ("JPY", "¥", "Japanese Yen"),
        ],
    )
    conn.commit()


def rand_amount(base):
    """Return a random amount around *base* (+/- 25%)."""
    spread = base * 0.25
    return int(random.uniform(base - spread, base + spread))


def populate_metric_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Helper: fetch ids
    cur.execute("SELECT id, name FROM segments;")
    segment_map = {name: sid for sid, name in cur.fetchall()}
    cur.execute("SELECT id, name FROM metrics;")
    metric_map = {name: mid for mid, name in cur.fetchall()}

    # 1. Insert TRUE rows for our question
    ewc_id = segment_map["Entergy Wholesale Commodities"]
    net_rev_id = metric_map["net_revenue"]
    for yr, amt in TRUE_NET_REVENUE.items():
        cur.execute(
            "INSERT INTO segment_metrics (segment_id, metric_id, year, amount_millions) VALUES (?, ?, ?, ?);",
            (ewc_id, net_rev_id, yr, amt),
        )

    # 2. Insert distractor rows for SAME metric but other years and segments
    random.seed(42)
    for seg_name in SEGMENTS:
        seg_id = segment_map[seg_name]
        for yr in EXTRA_YEARS:
            # ensure we don't override PK
            if seg_name == "Entergy Wholesale Commodities" and yr in TRUE_NET_REVENUE:
                continue
            cur.execute(
                "INSERT INTO segment_metrics (segment_id, metric_id, year, amount_millions) VALUES (?, ?, ?, ?);",
                (seg_id, net_rev_id, yr, rand_amount(1500)),
            )

    # 3. Insert other metrics (operating_income, etc.) with random data
    other_metrics = [m for m in METRICS if m != "net_revenue"]
    for seg_name in SEGMENTS:
        seg_id = segment_map[seg_name]
        for metric in other_metrics:
            metric_id = metric_map[metric]
            for yr in list(TRUE_NET_REVENUE.keys()) + EXTRA_YEARS:
                cur.execute(
                    "INSERT INTO segment_metrics (segment_id, metric_id, year, amount_millions) VALUES (?, ?, ?, ?);",
                    (seg_id, metric_id, yr, rand_amount(800)),
                )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_reference_tables(conn)
        populate_metric_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
