import argparse
import sqlite3
from datetime import datetime

"""
synthetic_db_generator.py
------------------------
Creates a minimal SQLite database that models Ball Corporation’s 2010 acquisition
activity needed to answer the question:

    "In June 2010, what was the implied total value of the joint-venture metal
    beverage can plant in the PRC, in $ million?"

We only create the tables/rows strictly required for the calculation.  A single
`acquisitions` table is sufficient at this stage.  (The augmented version will
split the information across several tables.)

Schema – table `acquisitions`
    id                INTEGER  PRIMARY KEY
    target            TEXT     – Name/description of the acquired entity
    announce_date     TEXT     – ISO date string: YYYY-MM-DD
    percent_acquired  REAL     – Economic interest purchased (e.g. 65.0)
    cash_consideration_musd REAL – Cash paid (in millions of USD)
    notes             TEXT     – Free-form text (optional)
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisitions (
            id INTEGER PRIMARY KEY,
            target TEXT NOT NULL,
            announce_date TEXT NOT NULL,
            percent_acquired REAL NOT NULL,
            cash_consideration_musd REAL NOT NULL,
            location TEXT,
            notes TEXT
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    acquisitions_data = [
        # The PRC joint-venture deal – this is the one our question targets.
        {
            "target": "Sanshui (Foshan) metal beverage can & end plant JV",
            "announce_date": "2010-06-15",  # any day in June 2010 suffices
            "percent_acquired": 65.0,
            "cash_consideration_musd": 86.9,
            "location": "PRC",
            "notes": "Ball acquired Jianlibao's 65% interest in the JV plant."
        },
        # Latapack-Ball incremental stake purchase (Brazil) – distractor row.
        {
            "target": "Latapack-Ball beverage packaging JV (Brazil)",
            "announce_date": "2010-08-20",
            "percent_acquired": 10.1,
            "cash_consideration_musd": 46.2,
            "location": "Brazil",
            "notes": "Incremental stake increasing total ownership to 60.1%."
        },
        # Neuman Aluminum acquisition (100% assumed here for simplicity) – distractor.
        {
            "target": "Neuman Aluminum (slug manufacturer)",
            "announce_date": "2010-07-06",
            "percent_acquired": 100.0,
            "cash_consideration_musd": 62.0,
            "location": "USA/Canada",
            "notes": "Acquisition of leading aluminum slug producer."
        },
    ]

    cur.executemany(
        """
        INSERT INTO acquisitions (
            target,
            announce_date,
            percent_acquired,
            cash_consideration_musd,
            location,
            notes
        ) VALUES (
            :target,
            :announce_date,
            :percent_acquired,
            :cash_consideration_musd,
            :location,
            :notes
        );
        """,
        acquisitions_data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate the synthetic finance SQLite database needed for the task."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
