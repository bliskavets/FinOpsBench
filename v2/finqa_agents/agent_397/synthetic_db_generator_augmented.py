import argparse
import os
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a more elaborate SQLite database than the initial version.  The
schema purposely introduces additional indirection so that answering the
same question (average Aeronautics operating profit 2008-2010) requires
joining multiple tables, thereby lengthening the reasoning path for an
agent.

Schema (overview)
=================
segments
    segment_id   INTEGER  PRIMARY KEY
    name         TEXT     UNIQUE NOT NULL        -- e.g. "Aeronautics"

metrics
    metric_id    INTEGER  PRIMARY KEY
    name         TEXT     UNIQUE NOT NULL        -- e.g. "operating_profit"

segment_metric_yearly
    segment_id   INTEGER  FK->segments.segment_id
    metric_id    INTEGER  FK->metrics.metric_id
    year         INTEGER
    value_mil    INTEGER                        -- value in millions
    PRIMARY KEY (segment_id, metric_id, year)

#  ── Additional noise / distraction tables  ──────────────────────────────
programs
    program_id   INTEGER  PRIMARY KEY
    name         TEXT UNIQUE NOT NULL           -- e.g. "F-35 Lightning II"
    segment_id   INTEGER  FK -> segments

deliveries
    program_id   INTEGER  FK -> programs
    year         INTEGER
    units        INTEGER
    PRIMARY KEY (program_id, year)

financial_news   -- text noise not required for the answer
    id           INTEGER PRIMARY KEY
    year         INTEGER
    headline     TEXT
    body         TEXT

The key figures required to compute the answer are stored *only* in the
segment_metric_yearly table but the agent must know how to traverse from
segment-name → segment_id, metric-name → metric_id, then pull yearly rows.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------


def _create_tables(cur: sqlite3.Cursor):
    cur.executescript(
        """
        DROP TABLE IF EXISTS deliveries;
        DROP TABLE IF EXISTS programs;
        DROP TABLE IF EXISTS segment_metric_yearly;
        DROP TABLE IF EXISTS metrics;
        DROP TABLE IF EXISTS segments;
        DROP TABLE IF EXISTS financial_news;

        CREATE TABLE segments (
            segment_id INTEGER PRIMARY KEY,
            name       TEXT UNIQUE NOT NULL
        );

        CREATE TABLE metrics (
            metric_id INTEGER PRIMARY KEY,
            name      TEXT UNIQUE NOT NULL
        );

        CREATE TABLE segment_metric_yearly (
            segment_id INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            value_mil  INTEGER NOT NULL,
            PRIMARY KEY (segment_id, metric_id, year),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id),
            FOREIGN KEY (metric_id)  REFERENCES metrics(metric_id)
        );

        CREATE TABLE programs (
            program_id  INTEGER PRIMARY KEY,
            name        TEXT UNIQUE NOT NULL,
            segment_id  INTEGER NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );

        CREATE TABLE deliveries (
            program_id INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            units      INTEGER NOT NULL,
            PRIMARY KEY (program_id, year),
            FOREIGN KEY (program_id) REFERENCES programs(program_id)
        );

        CREATE TABLE financial_news (
            id       INTEGER PRIMARY KEY,
            year     INTEGER,
            headline TEXT,
            body     TEXT
        );
        """
    )


def _insert_dimensional_data(cur: sqlite3.Cursor):
    # segments
    segments = [
        (1, "Aeronautics"),
        (2, "Missiles & Fire Control"),
        (3, "Space"),
        (4, "Rotary & Mission Systems"),
    ]
    cur.executemany("INSERT INTO segments (segment_id, name) VALUES (?, ?);", segments)

    # metrics
    metrics = [
        (1, "operating_profit"),
        (2, "net_sales"),
        (3, "backlog"),
        (4, "operating_margin"),
    ]
    cur.executemany("INSERT INTO metrics (metric_id, name) VALUES (?, ?);", metrics)

    # programs (only a few, mixture of relevant and irrelevant)
    programs = [
        (1, "F-35 Lightning II", 1),
        (2, "F-16 Fighting Falcon", 1),
        (3, "THAAD", 2),
        (4, "GPS III", 3),
    ]
    cur.executemany(
        "INSERT INTO programs (program_id, name, segment_id) VALUES (?, ?, ?);",
        programs,
    )


def _insert_fact_data(cur: sqlite3.Cursor):
    # Helper to fetch ids
    seg_id = cur.execute("SELECT segment_id FROM segments WHERE name = 'Aeronautics';").fetchone()[0]
    op_profit_metric_id = cur.execute("SELECT metric_id FROM metrics WHERE name = 'operating_profit';").fetchone()[0]

    # Insert Aeronautics operating profit 2008-2010 (values from scenario)
    aeronautics_profit_rows: List[Tuple[int, int, int, int]] = [
        (seg_id, op_profit_metric_id, 2008, 1433),
        (seg_id, op_profit_metric_id, 2009, 1577),
        (seg_id, op_profit_metric_id, 2010, 1502),
    ]
    cur.executemany(
        """
        INSERT INTO segment_metric_yearly (segment_id, metric_id, year, value_mil)
        VALUES (?, ?, ?, ?);
        """,
        aeronautics_profit_rows,
    )

    # Add *irrelevant* operating profit rows for other segments and extra years
    other_segments = cur.execute("SELECT segment_id FROM segments WHERE segment_id != ?;", (seg_id,)).fetchall()
    for (other_seg_id,) in other_segments:
        for yr in (2007, 2008, 2009, 2010, 2011):
            val = 1000 + (other_seg_id * 50) + (yr % 5) * 20  # arbitrary noise
            cur.execute(
                "INSERT INTO segment_metric_yearly (segment_id, metric_id, year, value_mil) VALUES (?, ?, ?, ?);",
                (other_seg_id, op_profit_metric_id, yr, val),
            )

    # Insert some other metric values for Aeronautics to distract
    net_sales_metric_id = cur.execute("SELECT metric_id FROM metrics WHERE name = 'net_sales';").fetchone()[0]
    net_sales_rows = [
        (seg_id, net_sales_metric_id, 2008, 11473),
        (seg_id, net_sales_metric_id, 2009, 12201),
        (seg_id, net_sales_metric_id, 2010, 13235),
    ]
    cur.executemany(
        "INSERT INTO segment_metric_yearly (segment_id, metric_id, year, value_mil) VALUES (?, ?, ?, ?);",
        net_sales_rows,
    )

    # Deliveries table – extra noise
    deliveries_rows = [
        (1, 2008, 12),  # F-35 deliveries example numbers (noise)
        (1, 2009, 19),
        (1, 2010, 22),
        (2, 2008, 28),  # F-16
        (2, 2009, 31),
        (2, 2010, 20),
    ]
    cur.executemany(
        "INSERT INTO deliveries (program_id, year, units) VALUES (?, ?, ?);",
        deliveries_rows,
    )

    # Random financial news – complete distraction
    news_rows = [
        (1, 2009, "New Satellite Contract Awarded", "LockCorp secured a GPS III contract worth $1B."),
        (2, 2010, "C-130J Delivery Milestone", "The 200th C-130J Super Hercules was delivered this year."),
    ]
    cur.executemany(
        "INSERT INTO financial_news (id, year, headline, body) VALUES (?, ?, ?, ?);",
        news_rows,
    )


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def build_augmented_database(db_path: str):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        _create_tables(cur)
        _insert_dimensional_data(cur)
        _insert_fact_data(cur)
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    build_augmented_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
