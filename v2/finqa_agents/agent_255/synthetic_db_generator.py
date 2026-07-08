import argparse
import sqlite3

"""
This script generates a lightweight SQLite database that is *just sufficient* to
answer the question:
    "What percentage of total revenues consisted of E&P production in 2012?"

Schema ( kept intentionally small at this stage )
-------------------------------------------------
revenue_by_segment
    segment TEXT          -- e.g. 'e&p', 'osm', 'total', ...
    year    INTEGER       -- fiscal year
    amount  REAL          -- revenue amount in millions of USD

Only a handful of rows are inserted – enough to let an agent retrieve both the
E&P revenue for 2012 and the company-wide total revenue for the same year.  A
few additional rows unrelated to the answer (different segments / years) are
added so that the DB is not trivially tiny, but the answer is still directly
obtainable.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS revenue_by_segment (
            segment TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount REAL NOT NULL,
            PRIMARY KEY (segment, year)
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    rows = [
        # 2012 data (relevant year) – figures taken from the scenario
        ("e&p", 2012, 14084.0),
        ("osm", 2012, 1552.0),
        ("ig", 2012, 2014.0),
        ("total", 2012, 15688.0),
        # 2011 data (decoy / completeness)
        ("e&p", 2011, 13029.0),
        ("osm", 2011, 1588.0),
        ("ig", 2011, 93.0),
        ("total", 2011, 14663.0),
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO revenue_by_segment (segment, year, amount) VALUES (?,?,?);",
        rows,
    )
    conn.commit()


def main(db_path: str):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where SQLite DB will be stored")
    args = parser.parse_args()

    main(args.output)
