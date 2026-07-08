import argparse
import os
import sqlite3
from datetime import datetime

"""
Augmented synthetic database generator for the contractual-obligations scenario.

Compared with the simple version, the information is now split across multiple
inter-related tables and polluted with a handful of additional (irrelevant)
obligation categories so that the reasoning chain needed to obtain the correct
answer becomes longer and more brittle for agentic models.

Schema overview
---------------
1. obligation_categories
   ├─ id            INTEGER  primary-key
   ├─ category_name TEXT
   ├─ obligation_type TEXT      e.g. "debt", "lease", "purchase", ...
   └─ notes         TEXT        arbitrary disclosure text

2. payment_periods
   ├─ id           INTEGER  primary-key
   ├─ label        TEXT     canonical label in the disclosure (e.g. "fiscal_2020")
   ├─ start_fy     INTEGER  first fiscal year included in the bucket (nullable for
                             the catch-all "total" bucket)
   └─ end_fy       INTEGER  last fiscal year included in the bucket (nullable)

3. payment_schedule
   ├─ id            INTEGER  primary-key
   ├─ category_id   INTEGER  FK → obligation_categories(id)
   ├─ period_id     INTEGER  FK → payment_periods(id)
   └─ amount        REAL     value in millions

All monetary amounts are expressed in *millions* in order to match the original
SEC filing fragment.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

# -------------------------------------------------------------
#  Data to be inserted (same core numbers, plus some decoys)
# -------------------------------------------------------------

CORE_OBLIGATION_ROWS = [
    # category_name                                   obligation_type  notes              total  2020   2021_22  2023_24  after_2024
    ("long-term debt (excl. capital leases)",         "debt",         "primary",          9714.1, 550.8, 939.8, 2494.3, 5729.2),
    ("operating lease obligations",                  "lease",        "supplementary",     930.4, 214.3, 316.4, 193.6, 206.1),
    ("capital lease obligations",                    "lease",        "supplementary",     168.9, 6.4,   8.7,   2.9,   150.9),
    ("purchase obligations and other",               "purchase",     "supplementary",    2293.5, 1607.0, 292.5, 206.7, 187.3),
]

# A couple of red-herring categories the agent should ignore.
DECOY_OBLIGATION_ROWS = [
    ("interest payments on long-term debt",          "interest",     "irrelevant",        1234.0, 120.0, 300.0, 350.0, 464.0),
    ("short-term borrowings",                        "debt",         "current",            256.0, 256.0,   0.0,   0.0,    0.0),
]

ALL_ROWS = CORE_OBLIGATION_ROWS + DECOY_OBLIGATION_ROWS

PERIOD_DEFINITIONS = [
    ("total", None, None),               # Aggregate bucket
    ("fiscal_2020", 2020, 2020),
    ("fiscal_2021_2022", 2021, 2022),
    ("fiscal_2023_2024", 2023, 2024),
    ("after_2024", 2025, None),          # The disclosure uses the word "thereafter"
]

# -------------------------------------------------------------
#  Schema helpers
# -------------------------------------------------------------

def create_schema(con: sqlite3.Connection):
    cur = con.cursor()
    cur.executescript(
        """
        CREATE TABLE obligation_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name   TEXT NOT NULL UNIQUE,
            obligation_type TEXT NOT NULL,
            notes           TEXT
        );

        CREATE TABLE payment_periods (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            label      TEXT NOT NULL UNIQUE,
            start_fy   INTEGER,   -- nullable
            end_fy     INTEGER    -- nullable (NULL = open-ended)
        );

        CREATE TABLE payment_schedule (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            period_id   INTEGER NOT NULL,
            amount      REAL    NOT NULL,
            FOREIGN KEY (category_id) REFERENCES obligation_categories(id),
            FOREIGN KEY (period_id)   REFERENCES payment_periods(id)
        );
        """
    )
    con.commit()


def populate_periods(con: sqlite3.Connection):
    cur = con.cursor()
    cur.executemany(
        "INSERT INTO payment_periods (label, start_fy, end_fy) VALUES (?, ?, ?);",
        PERIOD_DEFINITIONS,
    )
    con.commit()


def populate_categories_and_schedules(con: sqlite3.Connection):
    cur = con.cursor()

    # Insert categories
    category_rows = [(row[0], row[1], row[2]) for row in ALL_ROWS]
    cur.executemany(
        "INSERT INTO obligation_categories (category_name, obligation_type, notes) VALUES (?, ?, ?);",
        category_rows,
    )

    # Build a mapping from period label to id for quick lookups
    cur.execute("SELECT id, label FROM payment_periods;")
    period_map = {label: pid for pid, label in cur.fetchall()}

    # Insert schedules per period for every category
    for cat_row in ALL_ROWS:
        cat_name = cat_row[0]
        total, p2020, p2122, p2324, after = cat_row[3:]

        # get category_id
        cur.execute(
            "SELECT id FROM obligation_categories WHERE category_name = ?;",
            (cat_name,),
        )
        cat_id = cur.fetchone()[0]

        schedule_tuples = [
            (cat_id, period_map["total"], total),
            (cat_id, period_map["fiscal_2020"], p2020),
            (cat_id, period_map["fiscal_2021_2022"], p2122),
            (cat_id, period_map["fiscal_2023_2024"], p2324),
            (cat_id, period_map["after_2024"], after),
        ]
        cur.executemany(
            "INSERT INTO payment_schedule (category_id, period_id, amount) VALUES (?, ?, ?);",
            schedule_tuples,
        )

    con.commit()


# -------------------------------------------------------------
#  Main entry point
# -------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the SQLite database will be stored",
    )
    args = parser.parse_args()

    # Remove any pre-existing file so that re-running the generator starts fresh
    if os.path.exists(args.output):
        os.remove(args.output)

    con = sqlite3.connect(args.output)
    try:
        create_schema(con)
        populate_periods(con)
        populate_categories_and_schedules(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()
