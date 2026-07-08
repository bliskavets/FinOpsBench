import argparse
import sqlite3
import os
from typing import List, Tuple

"""
Augmented synthetic database generator
-------------------------------------
This script produces a more complex SQLite schema than the simple version that
contained only a single repurchase_data table.  The goal is to keep the
information required to answer the question (shares repurchased in December
2018 and in the whole 2018-Q4) while spreading the facts across several tables
and adding distracting / irrelevant data.

Schema overview
---------------
months
    id              INTEGER PRIMARY KEY
    name            TEXT UNIQUE              -- e.g. "December"
    month_num       INTEGER                  -- 1-12
    quarter         INTEGER                  -- 1-4

repurchase_summary
    id              INTEGER PRIMARY KEY
    month_id        INTEGER NOT NULL         -- FK → months(id)
    year            INTEGER NOT NULL
    shares_purchased_thousands INTEGER NOT NULL

quarter_aggregates
    id              INTEGER PRIMARY KEY
    year            INTEGER NOT NULL
    quarter         INTEGER NOT NULL
    total_shares_thousands INTEGER NOT NULL

repurchase_programs   (irrelevant noise for the agent)
    id              INTEGER PRIMARY KEY
    program_code    TEXT
    start_date      TEXT
    end_date        TEXT
    max_shares_millions INTEGER
"""

def build_month_rows() -> List[Tuple[str, int, int]]:
    """Return rows for all 12 months: (name, month_num, quarter)."""
    names = [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December",
    ]
    rows = []
    for i, name in enumerate(names, start=1):
        quarter = (i - 1) // 3 + 1
        rows.append((name, i, quarter))
    return rows


def insert_core_data(cur: sqlite3.Cursor):
    """Insert the factual data that will be needed for the task."""
    # Month lookup
    cur.executemany(
        "INSERT INTO months (name, month_num, quarter) VALUES (?, ?, ?)",
        build_month_rows(),
    )

    # Helper to fetch a month_id quickly
    def mid(name: str) -> int:
        cur.execute("SELECT id FROM months WHERE name = ?", (name,))
        return cur.fetchone()[0]

    # === TRUE DATA for 2018 Q4 (question relies on these) === #
    true_monthly_rows = [
        (mid("October"),  2018, 1204),
        (mid("November"), 2018, 1491),
        (mid("December"), 2018, 3458),
    ]
    cur.executemany(
        """
        INSERT INTO repurchase_summary (month_id, year, shares_purchased_thousands)
        VALUES (?, ?, ?)
        """,
        true_monthly_rows,
    )

    # Pre-calculated quarter aggregate row for convenience (could also be derived)
    cur.execute(
        """
        INSERT INTO quarter_aggregates (year, quarter, total_shares_thousands)
        VALUES (?, ?, ?)
        """,
        (2018, 4, 6153),
    )

    # === DISTRACTOR DATA (other quarters / years) === #
    # Randomly chosen share counts; they do NOT affect the answer.
    distractor_monthly_rows = [
        (mid("July"),     2018,  987),
        (mid("August"),   2018, 1102),
        (mid("September"),2018, 1310),
        (mid("October"),  2019, 1400),
        (mid("November"), 2019, 1500),
        (mid("December"), 2019, 1600),
    ]
    cur.executemany(
        "INSERT INTO repurchase_summary (month_id, year, shares_purchased_thousands) VALUES (?, ?, ?)",
        distractor_monthly_rows,
    )

    cur.executemany(
        "INSERT INTO quarter_aggregates (year, quarter, total_shares_thousands) VALUES (?, ?, ?)",
        [
            (2018, 3, 987 + 1102 + 1310),
            (2019, 4, 1400 + 1500 + 1600),
        ],
    )

    # === NOISE TABLE: repurchase_programs (never needed) === #
    cur.executemany(
        """
        INSERT INTO repurchase_programs (program_code, start_date, end_date, max_shares_millions)
        VALUES (?, ?, ?, ?)
        """,
        [
            ("PRG2018A", "2018-04-01", "2019-03-31", 100),
            ("PRG2019B", "2019-07-01", "2020-06-30", 150),
        ],
    )


def create_augmented_database(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. months table
    cur.execute(
        """
        CREATE TABLE months (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            month_num INTEGER NOT NULL CHECK(month_num BETWEEN 1 AND 12),
            quarter INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4)
        )
        """,
    )

    # 2. repurchase_summary (granular monthly facts)
    cur.execute(
        """
        CREATE TABLE repurchase_summary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            month_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            shares_purchased_thousands INTEGER NOT NULL,
            FOREIGN KEY (month_id) REFERENCES months(id)
        )
        """,
    )

    # 3. quarter_aggregates (sometimes helpful shortcut)
    cur.execute(
        """
        CREATE TABLE quarter_aggregates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            quarter INTEGER NOT NULL,
            total_shares_thousands INTEGER NOT NULL
        )
        """,
    )

    # 4. repurchase_programs — extra noise
    cur.execute(
        """
        CREATE TABLE repurchase_programs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            program_code TEXT,
            start_date TEXT,
            end_date TEXT,
            max_shares_millions INTEGER
        )
        """,
    )

    # Insert all data
    insert_core_data(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite database")
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
