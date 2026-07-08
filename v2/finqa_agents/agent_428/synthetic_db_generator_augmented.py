import argparse
import sqlite3
from pathlib import Path
from datetime import date

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a more sophisticated synthetic SQLite database representing Citi's
home-equity portfolio and assorted distracting information.  The schema is
expanded compared to the minimal version so that an agent has to perform
extra hops to arrive at the required numbers.

Schema overview
===============
1. snapshots
   id             INTEGER  PRIMARY KEY AUTOINCREMENT
   snapshot_date  TEXT     UNIQUE            -- ISO date string (YYYY-MM-DD)

2. loan_components
   id             INTEGER  PRIMARY KEY AUTOINCREMENT
   snapshot_id    INTEGER  NOT NULL          -- FK → snapshots.id
   component_type TEXT     NOT NULL          -- e.g. "HELOC", "FixedRate", "Other"
   amount_billion REAL     NOT NULL          -- in billions of USD

3. macro_trends   (completely irrelevant to the answer – red herring)
   id             INTEGER  PRIMARY KEY AUTOINCREMENT
   trend_date     TEXT     NOT NULL
   fed_funds_rate REAL     NOT NULL
   national_hpi   REAL     NOT NULL

The core data necessary to solve the target question are stored in the first
and second tables, but they are surrounded by additional, irrelevant rows and
tables to increase reasoning complexity.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS snapshots (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            snapshot_date  TEXT UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS loan_components (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            snapshot_id    INTEGER NOT NULL,
            component_type TEXT    NOT NULL,
            amount_billion REAL    NOT NULL,
            FOREIGN KEY(snapshot_id) REFERENCES snapshots(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS macro_trends (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            trend_date     TEXT NOT NULL,
            fed_funds_rate REAL NOT NULL,
            national_hpi   REAL NOT NULL
        );
        """
    )

    conn.commit()


def insert_snapshot(cur: sqlite3.Cursor, iso_date: str) -> int:
    """Insert a snapshot row and return its new id."""
    cur.execute("INSERT OR IGNORE INTO snapshots (snapshot_date) VALUES (?);", (iso_date,))
    cur.execute("SELECT id FROM snapshots WHERE snapshot_date = ?;", (iso_date,))
    (snapshot_id,) = cur.fetchone()
    return snapshot_id


def populate_core_data(conn: sqlite3.Connection):
    """Populate the snapshots and loan_components tables with realistic data."""
    cur = conn.cursor()

    # Data for several dates; only one row (2015-12-31) is ultimately needed.
    data = {
        "2014-12-31": {"HELOC": 18.0, "FixedRate": 6.8, "Other": 0.2},  # total = 25.0
        "2015-03-31": {"HELOC": 16.8, "FixedRate": 6.5, "Other": 0.2},  # total = 23.5
        "2015-06-30": {"HELOC": 16.7, "FixedRate": 6.1, "Other": 0.2},  # total = 23.0
        "2015-09-30": {"HELOC": 16.6, "FixedRate": 6.1, "Other": 0.2},  # total = 22.9
        "2015-12-31": {"HELOC": 16.5, "FixedRate": 6.3, "Other": 0.0},  # total = 22.8 (target)
        "2016-03-31": {"HELOC": 16.3, "FixedRate": 6.2, "Other": 0.2},  # total = 22.7
    }

    for iso_date, components in data.items():
        snapshot_id = insert_snapshot(cur, iso_date)
        for comp_name, amount in components.items():
            cur.execute(
                """
                INSERT INTO loan_components (snapshot_id, component_type, amount_billion)
                VALUES (?, ?, ?);
                """,
                (snapshot_id, comp_name, amount),
            )

    conn.commit()


def populate_macro_trends(conn: sqlite3.Connection):
    """Insert irrelevant macro-economic data as a distraction for agents."""
    cur = conn.cursor()
    # We add a handful of dummy records for each quarter 2014-2016.
    macro_rows = []
    for yr in (2014, 2015, 2016):
        for q_end_month in (3, 6, 9, 12):
            trend_date = date(yr, q_end_month, 31 if q_end_month in (3, 12) else 30).isoformat()
            rate = 0.25 if yr < 2016 else 0.5  # nonsense numbers
            hpi = 180.0 + (yr - 2014) * 5 + q_end_month * 0.2  # fabricated
            macro_rows.append((trend_date, rate, hpi))

    cur.executemany(
        """
        INSERT INTO macro_trends (trend_date, fed_funds_rate, national_hpi)
        VALUES (?, ?, ?);
        """,
        macro_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be saved.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # regenerate from scratch each run

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate_core_data(conn)
        populate_macro_trends(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
