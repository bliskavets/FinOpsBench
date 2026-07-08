import argparse
import sqlite3
from datetime import date, timedelta
import random

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* version of the database generator purposely produces a more
complex schema than the minimal one used in the first stages.  The extra
tables, columns and noisy rows are intended to make tool-use planning more
challenging for an autonomous agent while *still* keeping the ground-truth
information required to answer the evaluation question fully accessible (yet
buried a little deeper).

Schema overview
===============
1. companies
   - company_id   INTEGER  PRIMARY KEY
   - ticker       TEXT     UNIQUE NOT NULL (e.g. "XYZ")
   - name         TEXT

2. share_classes
   - class_id     INTEGER  PRIMARY KEY
   - company_id   INTEGER  NOT NULL    REFERENCES companies(company_id)
   - class_name   TEXT     NOT NULL    -- e.g. "Class A", "Class B"

3. quarterly_prices
   Composite primary key (company_id, class_id, year, quarter_label)
   - company_id      INTEGER  NOT NULL REFERENCES companies(company_id)
   - class_id        INTEGER  NOT NULL REFERENCES share_classes(class_id)
   - year            INTEGER  NOT NULL
   - quarter_label   TEXT     NOT NULL -- e.g. "quarter ended september 30"
   - high_price      REAL     NOT NULL
   - low_price       REAL     NOT NULL

4. daily_prices  *Noise / decoy table – not used to compute the answer*
   - id              INTEGER  PRIMARY KEY AUTOINCREMENT
   - company_id      INTEGER  NOT NULL REFERENCES companies(company_id)
   - class_id        INTEGER  NOT NULL REFERENCES share_classes(class_id)
   - trade_date      TEXT     NOT NULL  -- ISO date YYYY-MM-DD
   - high_price      REAL     NOT NULL
   - low_price       REAL     NOT NULL
   - close_price     REAL     NOT NULL

The target information (needed for the evaluation question) lives in
quarterly_prices **for company "XYZ" (id=1) and share class "Class A"
(class_id=1)**.  Everything else is distraction.
"""

# ---------------------------------------------------------------------------
# Helper – fabricate simple daily price series around a baseline quarterly
# high/low to populate the decoy table.
# ---------------------------------------------------------------------------

def _generate_fake_daily_rows(company_id: int, class_id: int, year: int,
                              quarter_start: date, quarter_end: date,
                              high_q: float, low_q: float):
    """Yield tuples ready for INSERT into *daily_prices* for each business day."""
    day = quarter_start
    while day <= quarter_end:
        # Skip weekends for realism
        if day.weekday() < 5:
            # Simulate a daily range inside the quarterly high/low bounds
            intraday_high = round(random.uniform(low_q, high_q), 2)
            intraday_low = round(random.uniform(low_q * 0.95, intraday_high), 2)
            close = round(random.uniform(intraday_low, intraday_high), 2)
            yield (company_id, class_id, day.isoformat(), intraday_high,
                   intraday_low, close)
        day += timedelta(days=1)


# ---------------------------------------------------------------------------
# Seed data (truth values taken from the scenario)
# ---------------------------------------------------------------------------

COMPANIES = [
    (1, "XYZ", "Example Corp"),
    (2, "ABC", "Another Business Co."),  # decoy
]

SHARE_CLASSES = [
    (1, 1, "Class A"),  # target rows live here
    (2, 1, "Class B"),  # distraction – different pricing multiplier
    (3, 2, "Common"),   # decoy company
]

# Core quarterly prices for the ground-truth company / share class
# ------------------------------------------------------------------
QUARTERLY_PRICES_TARGET = [
    # (year, quarter_label, high, low)
    (2004, "quarter ended march 31",      13.12,  9.89),
    (2004, "quarter ended june 30",        16.00, 11.13),
    (2004, "quarter ended september 30",   15.85, 13.10),
    (2004, "quarter ended december 31",    18.75, 15.19),
    (2005, "quarter ended march 31",       19.28, 17.30),
    (2005, "quarter ended june 30",        21.16, 16.28),
    (2005, "quarter ended september 30",   25.20, 20.70),  # <- **needed**
    (2005, "quarter ended december 31",    28.33, 22.73),
    (2006, "quarter ended march 31",       35.28, 28.30),
    (2006, "quarter ended june 30",        37.16, 30.28),
    (2006, "quarter ended september 30",   40.05, 32.70),  # <- **needed**
    (2006, "quarter ended december 31",    42.33, 34.73),
]

# Distraction quarterly prices for Class B (80% of Class A values) & company 2
QUARTERLY_PRICES_DISTRACTION = []
for year, q_label, high_a, low_a in QUARTERLY_PRICES_TARGET:
    # Class B rows (company 1, class_id=2)
    QUARTERLY_PRICES_DISTRACTION.append(
        (1, 2, year, q_label, round(high_a * 0.8, 2), round(low_a * 0.8, 2))
    )

# Company 2 gets arbitrary values around another baseline
BASELINE_ABC = 10.0
for yr in (2004, 2005, 2006, 2007):
    for q_label in [
        "quarter ended march 31",
        "quarter ended june 30",
        "quarter ended september 30",
        "quarter ended december 31",
    ]:
        high = round(BASELINE_ABC + random.uniform(0, 5), 2)
        low = round(high - random.uniform(1, 2), 2)
        QUARTERLY_PRICES_DISTRACTION.append((2, 3, yr, q_label, high, low))


# ---------------------------------------------------------------------------
# Building the database
# ---------------------------------------------------------------------------

def build_database(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop any existing tables for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS daily_prices;
        DROP TABLE IF EXISTS quarterly_prices;
        DROP TABLE IF EXISTS share_classes;
        DROP TABLE IF EXISTS companies;
        """
    )

    # Create schema
    cur.execute(
        """CREATE TABLE companies (
                company_id INTEGER PRIMARY KEY,
                ticker     TEXT UNIQUE NOT NULL,
                name       TEXT
            )"""
    )

    cur.execute(
        """CREATE TABLE share_classes (
                class_id    INTEGER PRIMARY KEY,
                company_id  INTEGER NOT NULL REFERENCES companies(company_id),
                class_name  TEXT    NOT NULL
            )"""
    )

    cur.execute(
        """CREATE TABLE quarterly_prices (
                company_id     INTEGER NOT NULL REFERENCES companies(company_id),
                class_id       INTEGER NOT NULL REFERENCES share_classes(class_id),
                year           INTEGER NOT NULL,
                quarter_label  TEXT    NOT NULL,
                high_price     REAL    NOT NULL,
                low_price      REAL    NOT NULL,
                PRIMARY KEY (company_id, class_id, year, quarter_label)
            )"""
    )

    cur.execute(
        """CREATE TABLE daily_prices (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id   INTEGER NOT NULL REFERENCES companies(company_id),
                class_id     INTEGER NOT NULL REFERENCES share_classes(class_id),
                trade_date   TEXT    NOT NULL,
                high_price   REAL    NOT NULL,
                low_price    REAL    NOT NULL,
                close_price  REAL    NOT NULL
            )"""
    )

    # Insert companies & share classes
    cur.executemany("INSERT INTO companies VALUES (?, ?, ?)", COMPANIES)
    cur.executemany("INSERT INTO share_classes VALUES (?, ?, ?)", SHARE_CLASSES)

    # Insert quarterly prices – target rows first
    target_rows_q = [
        (1, 1, yr, ql, hi, lo)
        for yr, ql, hi, lo in QUARTERLY_PRICES_TARGET
    ]
    cur.executemany(
        "INSERT INTO quarterly_prices VALUES (?, ?, ?, ?, ?, ?)", target_rows_q
    )

    # Insert distraction rows
    cur.executemany(
        "INSERT INTO quarterly_prices VALUES (?, ?, ?, ?, ?, ?)",
        QUARTERLY_PRICES_DISTRACTION,
    )

    # Populate daily_prices with fake series for both companies / classes
    # We only generate data for 2005 & 2006 to keep DB size reasonable
    for (company_id, class_id, year, quarter_label, high_q, low_q) in (
        target_rows_q + QUARTERLY_PRICES_DISTRACTION
    ):
        if year not in (2005, 2006):
            continue  # skip other years for daily prices
        # determine quarter date range (simplified)
        if "march" in quarter_label:
            start = date(year, 1, 1)
            end = date(year, 3, 31)
        elif "june" in quarter_label:
            start = date(year, 4, 1)
            end = date(year, 6, 30)
        elif "september" in quarter_label:
            start = date(year, 7, 1)
            end = date(year, 9, 30)
        else:  # december quarter
            start = date(year, 10, 1)
            end = date(year, 12, 31)

        rows = list(
            _generate_fake_daily_rows(company_id, class_id, year, start, end, high_q, low_q)
        )
        cur.executemany(
            """INSERT INTO daily_prices
               (company_id, class_id, trade_date, high_price, low_price, close_price)
               VALUES (?, ?, ?, ?, ?, ?)""",
            rows,
        )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to save the generated SQLite database.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic finance DB created at: {args.output}")