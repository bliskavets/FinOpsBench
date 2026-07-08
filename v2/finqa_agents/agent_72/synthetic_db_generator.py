import argparse
import sqlite3
import os

"""
synthetic_db_generator.py
------------------------
Creates a small SQLite database that contains exactly the information
needed to answer the question:
    "What is the growth rate in operating profit for MST in 2012?"

The DB schema is intentionally simple at this stage – it will be
expanded in the augmented version.  For now we only keep one table that
stores several financial metrics for the MST business segment for the
three consecutive years 2010-2012.
"""

MST_DATA = [
    # year, net_sales, operating_profit, operating_margin, backlog_year_end
    (2010, 7443, 713, 9.6, 10600),
    (2011, 7132, 645, 9.0, 10500),
    (2012, 7579, 737, 9.7, 10700),
]


def create_connection(path: str):
    """Open a connection to the sqlite DB (creating directories if needed)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return sqlite3.connect(path)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financials (
            segment TEXT NOT NULL,
            year INTEGER NOT NULL,
            net_sales REAL,
            operating_profit REAL,
            operating_margin REAL,
            backlog_year_end REAL,
            PRIMARY KEY (segment, year)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO financials
            (segment, year, net_sales, operating_profit, operating_margin, backlog_year_end)
        VALUES
            ('MST', ?, ?, ?, ?, ?);
        """,
        MST_DATA,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB will be stored",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    create_schema(conn)
    populate_data(conn)
    conn.close()


if __name__ == "__main__":
    main()