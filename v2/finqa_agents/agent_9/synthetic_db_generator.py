import argparse
import sqlite3
from pathlib import Path

"""
Synthetic database generator for the share-repurchase scenario.
The database is minimal and only contains the information required to
answer the question about the cash outflow related to the December 2018
repurchase period.

It creates one table, repurchase_periods, with the following columns:
    id                        INTEGER PRIMARY KEY
    period_label              TEXT            – human readable label
    start_date                TEXT (ISO)      – yyyy-mm-dd
    end_date                  TEXT (ISO)      – yyyy-mm-dd
    shares_purchased_total    INTEGER         – total number of shares purchased (includes tax-withholding surrenders)
    avg_price_paid            REAL            – weighted average price paid per share in US dollars
    shares_purchased_public   INTEGER         – shares repurchased under the publicly announced plan
    remaining_auth_millions   REAL            – authorisation remaining after the end date (millions of USD)

Only three rows (the ones appearing in the disclosure) are inserted.  They
are sufficient for every subsequent tool and plan that lead to the final
answer of 56.6 million.
"""

def make_connection(db_path: Path):
    """Create a sqlite connection (and file if it does not yet exist)."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    return conn

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS repurchase_periods;")
    cur.execute(
        """
        CREATE TABLE repurchase_periods (
            id INTEGER PRIMARY KEY,
            period_label TEXT,
            start_date TEXT,
            end_date TEXT,
            shares_purchased_total INTEGER,
            avg_price_paid REAL,
            shares_purchased_public INTEGER,
            remaining_auth_millions REAL
        );
        """
    )
    conn.commit()


def insert_seed_data(conn: sqlite3.Connection):
    data = [
        # id, label, start, end, shares_total, avg_price, shares_public, remaining_auth
        (
            1,
            "September 30 2018 – November 3 2018",
            "2018-09-30",
            "2018-11-03",
            543_900,
            42.64,
            495_543,
            254.0,
        ),
        (
            2,
            "November 4 2018 – December 1 2018",
            "2018-11-04",
            "2018-12-01",
            650_048,
            44.49,
            623_692,
            226.0,
        ),
        (
            3,
            "December 2 2018 – December 29 2018",
            "2018-12-02",
            "2018-12-29",
            1_327_657,
            42.61,
            1_203_690,
            175.0,
        ),
    ]
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO repurchase_periods
            (id, period_label, start_date, end_date, shares_purchased_total,
             avg_price_paid, shares_purchased_public, remaining_auth_millions)
        VALUES (?,?,?,?,?,?,?,?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for the share-repurchase scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite db will be stored.")
    args = parser.parse_args()

    conn = make_connection(Path(args.output))
    try:
        create_schema(conn)
        insert_seed_data(conn)
        print(f"Synthetic database created at {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
