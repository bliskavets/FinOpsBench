import sqlite3
import argparse
import os

"""
This script creates a **very small** SQLite database that captures the information
necessary to answer the question:
    "What percentage of total aggregate contractual obligations is composed of long-term debt?"

Schema (initial version):
------------------------------------------------
contractual_obligations
    item                TEXT PRIMARY KEY
    total_amount        REAL   -- aggregate amount for the obligation type
    lt_1_year           REAL   -- < 1 year
    yrs_1_3             REAL   -- 1-3 years
    yrs_3_5             REAL   -- 3-5 years
    gt_5_years          REAL   -- > 5 years

Only the handful of rows that appear in the original disclosure are inserted.
This is sufficient for the non-augmented environment; more complexity will be
added in *synthetic_db_generator_augmented.py*.
"""

def build_database(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # (Re)create table
    cur.execute("DROP TABLE IF EXISTS contractual_obligations")
    cur.execute(
        """
        CREATE TABLE contractual_obligations (
            item TEXT PRIMARY KEY,
            total_amount REAL,
            lt_1_year REAL,
            yrs_1_3 REAL,
            yrs_3_5 REAL,
            gt_5_years REAL
        )
        """
    )

    # Insert rows as per scenario (amounts in millions of dollars)
    rows = [
        (
            "long-term debt", 261.0, 18.6, 181.2, 29.2, 32.0,
        ),
        ("fixed rate interest", 22.4, 6.1, 9.0, 5.1, 2.2),
        ("operating leases", 30.2, 7.2, 7.9, 5.4, 9.7),
        ("purchase obligations", 45.5, 45.5, None, None, None),
        ("total", 359.1, 77.4, 198.1, 39.7, 43.9),
    ]

    cur.executemany(
        "INSERT INTO contractual_obligations VALUES (?,?,?,?,?,?)",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB file to create")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic finance DB created at {args.output}")


if __name__ == "__main__":
    main()