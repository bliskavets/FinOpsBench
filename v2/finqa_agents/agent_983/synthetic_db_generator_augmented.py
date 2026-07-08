import argparse
import os
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic Finance DB  – Augmented (harder) version
# ---------------------------------------------------------------------------
# The schema is deliberately more granular than the minimal one so an agent has
# to perform several hops / aggregations to obtain the yearly operating margin
# for the Aeronautics segment.
#
# 1.  segments                 – master list of business segments.
# 2.  yearly_financial_summary – convenience numbers for ALL segments EXCEPT
#                                Aeronautics during 2013-2015 (a distraction).
# 3.  quarterly_financials     – granular numbers; the ONLY place that contains
#                                Aeronautics data for 2013-2015, forcing an
#                                aggregation step.
# 4.  metric_notes             – random helper table (irrelevant for the task)
#                                whose presence further increases schema noise.
# ---------------------------------------------------------------------------

AERONAUTICS_YEARS = {
    2015: {
        "net_sales": 15570,
        "operating_profit": 1681,
        "backlog": 31800,
    },
    2014: {
        "net_sales": 14920,
        "operating_profit": 1649,
        "backlog": 27600,
    },
    2013: {
        "net_sales": 14123,
        "operating_profit": 1612,
        "backlog": 28000,
    },
}

OTHER_SEGMENTS = [
    "Space",
    "Missiles & Fire Control",
    "Rotary & Mission Systems",
    "Cyber Solutions",
]

# Generate some dummy numbers for the distraction segments / years
import random, itertools
random.seed(42)

def random_money(low, high):
    return round(random.uniform(low, high), 2)


def create_tables(cur: sqlite3.Cursor):
    cur.executescript(
        """
        DROP TABLE IF EXISTS metric_notes;
        DROP TABLE IF EXISTS quarterly_financials;
        DROP TABLE IF EXISTS yearly_financial_summary;
        DROP TABLE IF EXISTS segments;

        CREATE TABLE segments (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT UNIQUE NOT NULL
        );

        CREATE TABLE yearly_financial_summary (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id        INTEGER NOT NULL,
            year              INTEGER NOT NULL,
            net_sales         REAL,
            operating_profit  REAL,
            backlog           REAL,
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        );

        CREATE TABLE quarterly_financials (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id       INTEGER NOT NULL,
            year             INTEGER NOT NULL,
            quarter          INTEGER CHECK(quarter BETWEEN 1 AND 4),
            net_sales        REAL,
            operating_profit REAL,
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        );

        CREATE TABLE metric_notes (
            metric_name TEXT PRIMARY KEY,
            description TEXT
        );
        """
    )


def populate_segments(cur: sqlite3.Cursor):
    # Insert Aeronautics first so we know its id (will be 1 because of AUTOINCREMENT)
    segments = ["Aeronautics"] + OTHER_SEGMENTS
    for name in segments:
        cur.execute("INSERT INTO segments (name) VALUES (?)", (name,))


def _segment_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT id FROM segments WHERE name = ?", (name,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Segment {name} not found after insertion.")
    return row[0]


def populate_yearly_summary(cur: sqlite3.Cursor):
    # Provide yearly summary for all segments **except** Aeronautics during
    # 2013-2015. For Aeronautics we only put older / newer years as decoys.
    aero_id = _segment_id(cur, "Aeronautics")
    for yr in [2011, 2012, 2016, 2017]:
        # fabricate some plausible but irrelevant numbers for Aeronautics
        ns = random_money(12000, 20000)
        op = random_money(1000, 2500)
        backlog = random_money(20000, 35000)
        cur.execute(
            """
            INSERT INTO yearly_financial_summary (segment_id, year, net_sales, operating_profit, backlog)
            VALUES (?, ?, ?, ?, ?)""",
            (aero_id, yr, ns, op, backlog),
        )

    # Yearly summary for every OTHER segment and every year 2011-2017 so an
    # agent can easily be distracted.
    for seg in OTHER_SEGMENTS:
        sid = _segment_id(cur, seg)
        for yr in range(2011, 2018):
            ns = random_money(3000, 12000)
            op = ns * random_money(0.08, 0.15)
            backlog = random_money(5000, 30000)
            cur.execute(
                "INSERT INTO yearly_financial_summary (segment_id, year, net_sales, operating_profit, backlog) VALUES (?,?,?,?,?)",
                (sid, yr, ns, op, backlog),
            )


def populate_quarterly_financials(cur: sqlite3.Cursor):
    aero_id = _segment_id(cur, "Aeronautics")
    # For 2013-2015 split the actual yearly values into 4 equal quarters.
    for yr, numbers in AERONAUTICS_YEARS.items():
        qs_net_sales = numbers["net_sales"] / 4
        qs_op_profit = numbers["operating_profit"] / 4
        for q in range(1, 5):
            cur.execute(
                """
                INSERT INTO quarterly_financials (segment_id, year, quarter, net_sales, operating_profit)
                VALUES (?,?,?,?,?)""",
                (
                    aero_id,
                    yr,
                    q,
                    qs_net_sales,
                    qs_op_profit,
                ),
            )

    # Also add quarterly rows for other segments as noise
    for seg in OTHER_SEGMENTS:
        sid = _segment_id(cur, seg)
        for yr in range(2011, 2018):
            for q in range(1, 5):
                ns = random_money(600, 3500)
                op = ns * random_money(0.09, 0.18)
                cur.execute(
                    "INSERT INTO quarterly_financials (segment_id, year, quarter, net_sales, operating_profit) VALUES (?,?,?,?,?)",
                    (sid, yr, q, ns, op),
                )


def populate_metric_notes(cur: sqlite3.Cursor):
    notes = {
        "net_sales": "Revenue recognised from sales of products and services.",
        "operating_profit": "Profit from operations before interest and taxes.",
        "backlog": "Future revenue expected from existing orders.",
    }
    for metric, desc in notes.items():
        cur.execute(
            "INSERT OR IGNORE INTO metric_notes (metric_name, description) VALUES (?,?)",
            (metric, desc),
        )


def create_db(db_path: str):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        create_tables(cur)
        populate_segments(cur)
        populate_yearly_summary(cur)
        populate_quarterly_financials(cur)
        populate_metric_notes(cur)
        conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database that will be generated.",
    )
    args = parser.parse_args()

    create_db(args.output)
    print(f"Augmented synthetic finance DB created at {args.output}")