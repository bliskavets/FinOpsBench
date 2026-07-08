import argparse
import os
import sqlite3
from datetime import datetime, date, timedelta
import random

"""
synthetic_db_generator_augmented.py
----------------------------------
This script produces a *richer* synthetic SQLite database than the minimal
version.  The goal is to introduce additional tables, columns and — most
importantly — distracting data so that an agent has to reason through
multiple hops (e.g. translate an index *name* into an *id*, pick the
relevant *date* rows, ignore many irrelevant rows, etc.).

Schema (high-level)
===================
1. indices
   * id          INTEGER  PK
   * name        TEXT     UNIQUE
   * provider    TEXT
   * sector      TEXT
   * inception   TEXT     YYYY-MM-DD

2. index_prices  (one row per index per *year-end*)
   * id                     INTEGER  PK
   * index_id               INTEGER  FK → indices(id)
   * date                   TEXT     YYYY-MM-DD (always 31-Dec-YYYY in this generator)
   * closing_price          REAL     (dummy data; **NOT** used for the answer)
   * cumulative_return_val  REAL     (value of $100 invested on 31-Dec-2010)

3. holidays  (entirely irrelevant to the task, acts as extra noise)
   * id      INTEGER PK
   * country TEXT
   * day     TEXT  YYYY-MM-DD
   * name    TEXT

Only a *subset* of rows is required to compute the correct answer, but the
script produces many more rows to increase the search space.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"


def create_connection(db_path: str) -> sqlite3.Connection:
    if os.path.exists(db_path):
        os.remove(db_path)  # start afresh each time
    return sqlite3.connect(db_path)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE indices (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT UNIQUE NOT NULL,
            provider   TEXT,
            sector     TEXT,
            inception  TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE index_prices (
            id                    INTEGER PRIMARY KEY AUTOINCREMENT,
            index_id              INTEGER NOT NULL,
            date                  TEXT NOT NULL,  -- YYYY-MM-DD (ISO)
            closing_price         REAL NOT NULL,
            cumulative_return_val REAL NOT NULL,
            FOREIGN KEY(index_id) REFERENCES indices(id)
        );
        """
    )

    # Completely unrelated table → distraction
    cur.execute(
        """
        CREATE TABLE holidays (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            country TEXT,
            day     TEXT,
            name    TEXT
        );
        """
    )

    conn.commit()


def seed_indices(conn: sqlite3.Connection) -> dict:
    """Insert index metadata and return a mapping name → id."""
    indices_meta = [
        ("S&P 500", "Standard & Poor's", "Equity", "1957-03-04"),
        ("KBW Bank Index", "KBW", "Banking", "1993-02-24"),
        ("S&P Financial Index", "Standard & Poor's", "Financial", "1995-01-01"),
        ("JPMorgan Chase", "NYSE", "Banking", "1969-05-19"),
        # Extra noise
        ("NASDAQ Composite", "NASDAQ", "Equity", "1971-02-05"),
        ("Dow Jones Industrial Average", "Dow Jones", "Equity", "1896-05-26"),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO indices (name, provider, sector, inception) VALUES (?, ?, ?, ?);",
        indices_meta,
    )
    conn.commit()

    # Build and return mapping
    cur.execute("SELECT id, name FROM indices;")
    return {row[1]: row[0] for row in cur.fetchall()}


def seed_index_prices(conn: sqlite3.Connection, index_id_map: dict):
    """Populate index_prices with both relevant data and plenty of distractors."""
    cur = conn.cursor()

    # True cumulative values for the *relevant* indices (taken from scenario)
    sp500_cumul = {2010: 100.00, 2011: 102.11, 2012: 118.44, 2013: 156.78, 2014: 178.22, 2015: 180.67}
    kbw_cumul   = {2010: 100.00, 2011:  76.82, 2012: 102.19, 2013: 140.77, 2014: 153.96, 2015: 154.71}
    spfin_cumul = {2010: 100.00, 2011:  82.94, 2012: 106.78, 2013: 144.79, 2014: 166.76, 2015: 164.15}
    jpm_cumul   = {2010: 100.00, 2011:  80.03, 2012: 108.98, 2013: 148.98, 2014: 163.71, 2015: 177.40}

    def yearly_rows(index_name: str, cumul_map: dict):
        for yr, val in cumul_map.items():
            # Simple pseudo closing price (irrelevant to the answer)
            closing_price = val + random.uniform(-1.0, 1.0)
            yield (
                index_id_map[index_name],
                f"{yr}-12-31",
                round(closing_price, 2),
                val,
            )

    rows = []
    rows.extend(yearly_rows("S&P 500", sp500_cumul))
    rows.extend(yearly_rows("KBW Bank Index", kbw_cumul))
    rows.extend(yearly_rows("S&P Financial Index", spfin_cumul))
    rows.extend(yearly_rows("JPMorgan Chase", jpm_cumul))

    # Add *lots* of extraneous data for other indices & intermediate dates
    extra_indices = ["NASDAQ Composite", "Dow Jones Industrial Average"]
    for idx in extra_indices:
        base = 100.0
        for yr in range(2008, 2019):  # longer range
            growth = random.uniform(-10, 15)  # wide random swings
            base *= 1 + (growth / 100)
            closing_price = base + random.uniform(-2, 2)
            rows.append(
                (
                    index_id_map[idx],
                    f"{yr}-12-31",
                    round(closing_price, 2),
                    round(base, 2),
                )
            )

    # Shuffle rows just to make ordering non-deterministic / harder
    random.shuffle(rows)

    cur.executemany(
        """
        INSERT INTO index_prices (index_id, date, closing_price, cumulative_return_val)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def seed_holidays(conn: sqlite3.Connection):
    """Populate an entirely irrelevant holidays table to increase noise."""
    cur = conn.cursor()
    holidays_rows = [
        ("US", "2015-12-25", "Christmas Day"),
        ("US", "2015-01-01", "New Year's Day"),
        ("UK", "2015-12-25", "Christmas Day"),
        ("JP", "2015-01-01", "New Year's Day"),
    ]
    cur.executemany(
        "INSERT INTO holidays (country, day, name) VALUES (?, ?, ?);",
        holidays_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic financial database.")
    parser.add_argument("--output", default=DB_DEFAULT_PATH, help="Where to write the SQLite DB file.")
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        idx_id_map = seed_indices(conn)
        seed_index_prices(conn, idx_id_map)
        seed_holidays(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic DB created at {args.output} (rows: {datetime.now().isoformat(timespec='seconds')})")


if __name__ == "__main__":
    main()
