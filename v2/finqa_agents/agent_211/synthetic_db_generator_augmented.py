import argparse
import sqlite3
from datetime import date, timedelta
import random

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* generator builds on top of the minimal database that was
created in ``synthetic_db_generator.py``.  It introduces a richer schema with
several additional tables as well as extra (irrelevant) data intended to make
tool–based reasoning more challenging for an autonomous agent.

Schema (all dates are stored as ISO formatted strings):

1. share_classes
   id      INTEGER  PK
   symbol  TEXT     UNIQUE (e.g. 'A', 'B')
   description TEXT

2. quarters
   id            INTEGER  PK
   year          INTEGER  (e.g. 2006)
   quarter_label TEXT     ('Q1', 'Q2', ...)
   start_date    DATE     first calendar day of quarter
   end_date      DATE     last  calendar day of quarter

3. quarter_price_stats
   id              INTEGER  PK
   quarter_id      INTEGER  FK -> quarters.id
   share_class_id  INTEGER  FK -> share_classes.id
   high_price      REAL
   low_price       REAL

4. daily_prices
   id              INTEGER  PK
   trade_date      DATE
   share_class_id  INTEGER  FK -> share_classes.id
   close           REAL
   volume          INTEGER   -- (irrelevant noise)

Only a *subset* of the rows are required to compute the correct answer:
   - Q4-2006 high for Class-A is 38.74
   - Closing price on 2007-02-22 for Class-A is 40.38
Everything else is decoy data.
"""

# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def first_day_of_quarter(year: int, q: str) -> date:
    mapping = {"Q1": (1, 1), "Q2": (4, 1), "Q3": (7, 1), "Q4": (10, 1)}
    month, day = mapping[q]
    return date(year, month, day)

def last_day_of_quarter(year: int, q: str) -> date:
    mapping = {"Q1": (3, 31), "Q2": (6, 30), "Q3": (9, 30), "Q4": (12, 31)}
    month, day = mapping[q]
    return date(year, month, day)

# ---------------------------------------------------------------------------
# Schema creation
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute("DROP TABLE IF EXISTS daily_prices;")
    cur.execute("DROP TABLE IF EXISTS quarter_price_stats;")
    cur.execute("DROP TABLE IF EXISTS quarters;")
    cur.execute("DROP TABLE IF EXISTS share_classes;")

    cur.execute(
        """
        CREATE TABLE share_classes (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol      TEXT    NOT NULL UNIQUE,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE quarters (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            year          INTEGER NOT NULL,
            quarter_label TEXT    NOT NULL,
            start_date    DATE    NOT NULL,
            end_date      DATE    NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE quarter_price_stats (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            quarter_id      INTEGER NOT NULL,
            share_class_id  INTEGER NOT NULL,
            high_price      REAL    NOT NULL,
            low_price       REAL    NOT NULL,
            FOREIGN KEY(quarter_id)     REFERENCES quarters(id),
            FOREIGN KEY(share_class_id) REFERENCES share_classes(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE daily_prices (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            trade_date      DATE    NOT NULL,
            share_class_id  INTEGER NOT NULL,
            close           REAL    NOT NULL,
            volume          INTEGER,
            FOREIGN KEY(share_class_id) REFERENCES share_classes(id)
        );
        """
    )

    conn.commit()

# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def seed_share_classes(conn: sqlite3.Connection):
    cur = conn.cursor()
    classes = [
        ("A", "Class A voting common stock"),
        ("B", "Class B non-voting common stock")  # irrelevant noise
    ]
    cur.executemany("INSERT INTO share_classes(symbol, description) VALUES (?, ?);", classes)
    conn.commit()


def seed_quarters(conn: sqlite3.Connection, start_year: int = 2005, end_year: int = 2007):
    cur = conn.cursor()
    records = []
    for yr in range(start_year, end_year + 1):
        for q_label in ("Q1", "Q2", "Q3", "Q4"):
            start_dt = first_day_of_quarter(yr, q_label)
            end_dt = last_day_of_quarter(yr, q_label)
            records.append((yr, q_label, start_dt.isoformat(), end_dt.isoformat()))
    cur.executemany(
        "INSERT INTO quarters(year, quarter_label, start_date, end_date) VALUES (?, ?, ?, ?);",
        records,
    )
    conn.commit()


def _lookup_id(conn: sqlite3.Connection, table: str, col: str, value):
    cur = conn.execute(f"SELECT id FROM {table} WHERE {col}=?;", (value,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Value '{value}' not found in {table}.{col}")
    return row[0]


def seed_quarter_price_stats(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Map share_class symbols to ids
    class_a_id = _lookup_id(conn, "share_classes", "symbol", "A")
    class_b_id = _lookup_id(conn, "share_classes", "symbol", "B")

    # Insert *actual* data for Class-A year 2006
    q4_2006_id = _lookup_id(conn, "quarters", "year || quarter_label", f"2006Q4") if False else None  # placeholder

    # The quarters table has separate columns; easier approach:
    cur.execute("SELECT id FROM quarters WHERE year=2006 AND quarter_label='Q4';")
    q4_2006_id = cur.fetchone()[0]

    actual_records = [
        # year, quarter_label, high, low for 2006 Class-A
        ("Q1", 32.68, 26.66),
        ("Q2", 35.75, 27.35),
        ("Q3", 36.92, 29.98),
        ("Q4", 38.74, 35.21),  # <-- critical record
    ]
    for q_label, high, low in actual_records:
        q_id = _lookup_id(conn, "quarters", "year || quarter_label", f"2006{q_label}") if False else None
        cur.execute("SELECT id FROM quarters WHERE year=? AND quarter_label=?;", (2006, q_label))
        q_id = cur.fetchone()[0]
        cur.execute(
            """
            INSERT INTO quarter_price_stats(quarter_id, share_class_id, high_price, low_price)
            VALUES (?, ?, ?, ?);
            """,
            (q_id, class_a_id, high, low),
        )

    # Insert *decoy* data for Class-A other years and for Class-B all years
    rng = random.Random(42)
    cur.execute("SELECT id, year, quarter_label FROM quarters;")
    for q_id, yr, q_label in cur.fetchall():
        # Skip the actual 2006 data we already inserted for Class-A
        if yr == 2006 and q_label in {rec[0] for rec in actual_records}:
            # Class-A already done, but need to add Class-B decoy
            high_b = rng.uniform(10.0, 45.0)
            low_b = max(5.0, high_b - rng.uniform(1.0, 10.0))
            cur.execute(
                "INSERT INTO quarter_price_stats(quarter_id, share_class_id, high_price, low_price) VALUES (?, ?, ?, ?);",
                (q_id, class_b_id, round(high_b, 2), round(low_b, 2)),
            )
            continue

        # For all other quarters insert both Class-A & Class-B decoys if missing
        for sc_id in (class_a_id, class_b_id):
            high = rng.uniform(15.0, 50.0)
            low = max(5.0, high - rng.uniform(1.0, 15.0))
            cur.execute(
                "INSERT INTO quarter_price_stats(quarter_id, share_class_id, high_price, low_price) VALUES (?, ?, ?, ?);",
                (q_id, sc_id, round(high, 2), round(low, 2)),
            )

    conn.commit()


def seed_daily_prices(conn: sqlite3.Connection):
    cur = conn.cursor()

    class_a_id = _lookup_id(conn, "share_classes", "symbol", "A")
    class_b_id = _lookup_id(conn, "share_classes", "symbol", "B")

    # Critical record: 2007-02-22 close for Class-A is 40.38
    critical_rows = [
        (date(2007, 2, 22), class_a_id, 40.38, 1_500_000),
    ]

    # Also store the same date for Class-B with decoy value
    critical_rows.append((date(2007, 2, 22), class_b_id, 30.12, 800_000))

    # Generate additional random daily prices for 2007-01-01 .. 2007-03-31 to clutter
    rng = random.Random(4242)
    start = date(2007, 1, 1)
    end = date(2007, 3, 31)
    delta = timedelta(days=1)
    current = start
    while current <= end:
        for sc_id in (class_a_id, class_b_id):
            # Skip the already-inserted critical rows to avoid duplicate primary key issues
            if current == date(2007, 2, 22):
                continue
            price = rng.uniform(20.0, 45.0) if sc_id == class_a_id else rng.uniform(15.0, 40.0)
            volume = rng.randint(100_000, 3_000_000)
            critical_rows.append((current, sc_id, round(price, 2), volume))
        current += delta

    cur.executemany(
        "INSERT INTO daily_prices(trade_date, share_class_id, close, volume) VALUES (?, ?, ?, ?);",
        [(d.isoformat(), sc_id, price, vol) for d, sc_id, price, vol in critical_rows],
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate *augmented* synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite database file to create/overwrite.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_share_classes(conn)
        seed_quarters(conn)
        seed_quarter_price_stats(conn)
        seed_daily_prices(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()