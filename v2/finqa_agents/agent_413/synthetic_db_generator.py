import argparse
import sqlite3
from pathlib import Path

"""
This script generates a SMALL synthetic SQLite database that contains exactly the
information required to answer the question:
    "What is the percentage change in comprehensive income attributable to
     NBCUniversal from 2014 to 2015?"

Schema
------
1. financial_metrics
   - metric_id   INTEGER PRIMARY KEY
   - metric_name TEXT (unique)

2. financial_values
   - id         INTEGER PRIMARY KEY
   - metric_id  INTEGER  (FK -> financial_metrics.metric_id)
   - year       INTEGER  (e.g. 2015)
   - value_mm   REAL     (numeric value in **millions**)

Only the single metric "comprehensive income attributable to nbcuniversal" is
populated for the years 2013-2015.  The two-table schema, even for one metric,
is intentional—later steps can expand it while keeping the original queries
stable.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Enable FK support just in case.
    cur.execute("PRAGMA foreign_keys = ON;")

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            metric_id   INTEGER PRIMARY KEY,
            metric_name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_values (
            id        INTEGER PRIMARY KEY,
            metric_id INTEGER NOT NULL,
            year      INTEGER NOT NULL,
            value_mm  REAL    NOT NULL,
            FOREIGN KEY(metric_id) REFERENCES financial_metrics(metric_id)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert the metric.
    metric_name = "comprehensive income attributable to nbcuniversal"
    cur.execute(
        "INSERT OR IGNORE INTO financial_metrics(metric_name) VALUES (?)",
        (metric_name,),
    )
    cur.execute(
        "SELECT metric_id FROM financial_metrics WHERE metric_name = ?",
        (metric_name,),
    )
    metric_id = cur.fetchone()[0]

    # Values are taken directly from the scenario table (in millions).
    data = [
        (metric_id, 2013, 2017.0),  # 2013 value
        (metric_id, 2014, 2972.0),  # 2014 value
        (metric_id, 2015, 3361.0),  # 2015 value
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO financial_values(metric_id, year, value_mm) VALUES (?,?,?)",
        data,
    )
    conn.commit()


def main(db_path: Path):
    # Make sure the parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created",
    )
    args = parser.parse_args()
    main(Path(args.output))
