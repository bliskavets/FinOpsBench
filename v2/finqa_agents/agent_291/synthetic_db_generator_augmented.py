import argparse
import os
import sqlite3
import random

"""
Augmented synthetic-database generator.

Compared with the minimal version, this script produces a richer schema that
introduces extra hops and distracting data while still keeping the real answer
reachable.

Schema (SQLite):

1. segments(
       segment_id   INTEGER PRIMARY KEY,
       name         TEXT UNIQUE NOT NULL
   )

2. financials(
       segment_id   INTEGER  REFERENCES segments(segment_id),
       year         INTEGER,
       metric       TEXT,              -- e.g. "net_sales_million", "operating_earnings_million"
       value        REAL,
       PRIMARY KEY (segment_id, year, metric)
   )

3. customer_groups(
       group_id     INTEGER PRIMARY KEY,
       description  TEXT UNIQUE
   )

4. customer_concentration(
       segment_id   INTEGER REFERENCES segments(segment_id),
       year         INTEGER,
       group_id     INTEGER REFERENCES customer_groups(group_id),
       percent      REAL,              -- numeric percent, e.g. 41.0 means 41 %
       PRIMARY KEY (segment_id, year, group_id)
   )

Extra rows and metrics unrelated to the target computation are inserted in
order to mislead naïve agents.
"""

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS segments (
            segment_id   INTEGER PRIMARY KEY,
            name         TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS financials (
            segment_id   INTEGER NOT NULL,
            year         INTEGER NOT NULL,
            metric       TEXT    NOT NULL,
            value        REAL    NOT NULL,
            PRIMARY KEY (segment_id, year, metric),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );

        CREATE TABLE IF NOT EXISTS customer_groups (
            group_id    INTEGER PRIMARY KEY,
            description TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS customer_concentration (
            segment_id   INTEGER NOT NULL,
            year         INTEGER NOT NULL,
            group_id     INTEGER NOT NULL,
            percent      REAL    NOT NULL,
            PRIMARY KEY (segment_id, year, group_id),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id),
            FOREIGN KEY (group_id)  REFERENCES customer_groups(group_id)
        );
        """
    )
    conn.commit()


def insert_static_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Segments
    # ------------------------------------------------------------------
    segments = [
        (1, "Home and Networks Mobility"),
        (2, "Personal Communications"),
        (3, "Enterprise Mobility"),
    ]
    cur.executemany("INSERT OR REPLACE INTO segments VALUES (?, ?);", segments)

    # ------------------------------------------------------------------
    # Customer groups
    # ------------------------------------------------------------------
    customer_groups = [
        (1, "Top5"),
        (2, "Top10"),
        (3, "InternationalCustomers"),
    ]
    cur.executemany("INSERT OR REPLACE INTO customer_groups VALUES (?, ?);", customer_groups)

    # ------------------------------------------------------------------
    # Financial metrics (in millions)
    # We inject multiple metrics and years including distractors.
    # ------------------------------------------------------------------
    def add_financial(segment_id: int, year: int, metric: str, value: float):
        cur.execute(
            "INSERT OR REPLACE INTO financials(segment_id, year, metric, value) VALUES (?,?,?,?);",
            (segment_id, year, metric, value),
        )

    # True data for the target segment
    target_financials = {
        2007: {"net_sales_million": 10014.0, "operating_earnings_million": 709.0},
        2008: {"net_sales_million": 10086.0, "operating_earnings_million": 918.0},
        2009: {"net_sales_million": 7963.0,  "operating_earnings_million": 558.0},
    }
    for year, metrics in target_financials.items():
        for metric, val in metrics.items():
            add_financial(1, year, metric, val)

    # Randomised but plausible data for other segments
    random.seed(42)
    for segment_id in (2, 3):
        for year in (2007, 2008, 2009):
            add_financial(segment_id, year, "net_sales_million", random.randint(6000, 12000))
            add_financial(segment_id, year, "operating_earnings_million", random.randint(300, 1000))
            # throw in a distractor metric
            add_financial(segment_id, year, "rnd_expense_million", random.randint(100, 500))

    # ------------------------------------------------------------------
    # Customer concentration data (percentages)
    # ------------------------------------------------------------------
    def add_concentration(segment_id: int, year: int, group_id: int, percent: float):
        cur.execute(
            "INSERT OR REPLACE INTO customer_concentration VALUES (?,?,?,?);",
            (segment_id, year, group_id, percent),
        )

    # Real percentages for target segment & group Top5
    add_concentration(1, 2007, 1, 39.0)
    add_concentration(1, 2008, 1, 41.0)  # <- crucial fact
    add_concentration(1, 2009, 1, 42.0)

    # Add some irrelevant concentration figures
    for segment_id in (1, 2, 3):
        for year in (2007, 2008, 2009):
            add_concentration(segment_id, year, 2, random.uniform(45.0, 75.0))
            add_concentration(segment_id, year, 3, random.uniform(30.0, 60.0))

    conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to DB file")
    args = parser.parse_args()

    # Ensure a clean slate
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        insert_static_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
