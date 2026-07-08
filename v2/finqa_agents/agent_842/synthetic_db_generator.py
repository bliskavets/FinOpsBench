import argparse
import sqlite3
import os

"""
This script creates a tiny SQLite database that models the contractual-obligations
note from the scenario.  The database provides just enough structure to let an
agent (via the abstraction layer that will be supplied in tools.py) retrieve the
figures required to compute the percentage of total obligations represented by
purchase obligations.

Schema
------
contractual_obligations
    id                       INTEGER PRIMARY KEY AUTOINCREMENT
    category                 TEXT                -- e.g. "purchase_obligations"
    total_amount_millions    REAL                -- total undiscounted amount
    lt1_amount_millions      REAL                -- < 1 year
    y1_3_amount_millions     REAL                -- 1-3 years
    y3_5_amount_millions     REAL                -- 3-5 years
    gt5_amount_millions      REAL                -- > 5 years

Only four rows are required for the current task, mirroring the table that
appears in the narrative, but the schema leaves room for many more obligation
categories should a future task need them.
"""

def create_connection(db_path: str) -> sqlite3.Connection:
    # Make sure directory exists.
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    return sqlite3.connect(db_path)


def initialise_schema(conn: sqlite3.Connection) -> None:
    with conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS contractual_obligations (
                id                     INTEGER PRIMARY KEY AUTOINCREMENT,
                category               TEXT UNIQUE NOT NULL,
                total_amount_millions  REAL  NOT NULL,
                lt1_amount_millions    REAL,
                y1_3_amount_millions   REAL,
                y3_5_amount_millions   REAL,
                gt5_amount_millions    REAL
            );
            """
        )


def populate_data(conn: sqlite3.Connection) -> None:
    data_rows = [
        # category, total, <1y, 1-3y, 3-5y, >5y
        ("long_term_debt", 5342, 428, 1434, 966, 2514),
        ("operating_leases", 536, 171, 206, 80, 79),
        ("purchase_obligations", 746, 655, 71, 14, 6),
        ("total", 6624, 1254, 1711, 1060, 2599),
    ]

    with conn:
        conn.executemany(
            """
            INSERT OR REPLACE INTO contractual_obligations (
                category,
                total_amount_millions,
                lt1_amount_millions,
                y1_3_amount_millions,
                y3_5_amount_millions,
                gt5_amount_millions
            ) VALUES (?,?,?,?,?,?)
            """,
            data_rows,
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path of the SQLite file to create/populate",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    initialise_schema(conn)
    populate_data(conn)
    conn.close()


if __name__ == "__main__":
    main()
