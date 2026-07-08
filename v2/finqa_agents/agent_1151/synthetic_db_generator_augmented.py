import argparse
import os
import sqlite3
import random
import datetime

"""
synthetic_db_generator_augmented.py
===================================
Creates a *richer* SQLite database than the minimal version so that the
information path to the correct answer is longer and more camouflaged.  The
schema introduces dimension tables (financial_items, amortisation schedules,
units, etc.) and populates them with both *relevant* and *distractor* rows.

Even though the DB is noticeably larger, the key facts needed to solve the
query remain embedded:
  • Accumulated amortisation for 2005  –  646,560  (thousands)
  • Forecast amortisation expense 2006 –  183.6    (millions)

Schema overview
---------------
1. financial_items
       item_id        INTEGER  PK
       item_name      TEXT     UNIQUE

2. yearly_amounts   (amounts are stored in *thousands of dollars*)
       year          INTEGER
       item_id       INTEGER   FK → financial_items
       amount_thousands INTEGER
       PRIMARY KEY (year, item_id)

3. amortisation_schedules
       schedule_id   INTEGER  PK
       description   TEXT

4. amortisation_schedule_details  (amounts stored in *millions of dollars*)
       schedule_id   INTEGER  FK → amortisation_schedules
       year          INTEGER
       expense_millions REAL
       PRIMARY KEY (schedule_id, year)

5. currency_units   (handy for conversion tools / distraction)
       unit          TEXT  PK      e.g. 'thousands', 'millions'
       factor        INTEGER       how many dollars a single “unit” equals

Plenty of superfluous rows are added (other financial items, unrelated
schedules, etc.) to deepen the search space and invite potential false paths.
"""


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def connect(db_path: str) -> sqlite3.Connection:
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    return sqlite3.connect(db_path)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Dimension – financial items
    cur.execute(
        """CREATE TABLE IF NOT EXISTS financial_items(
                item_id     INTEGER PRIMARY KEY AUTOINCREMENT,
                item_name   TEXT UNIQUE NOT NULL
            );"""
    )

    # Fact – yearly monetary amounts (all stored in *thousands*)
    cur.execute(
        """CREATE TABLE IF NOT EXISTS yearly_amounts(
                year              INTEGER NOT NULL,
                item_id           INTEGER NOT NULL,
                amount_thousands  INTEGER NOT NULL,
                PRIMARY KEY(year, item_id),
                FOREIGN KEY(item_id) REFERENCES financial_items(item_id)
            );"""
    )

    # Dimension – amortisation schedules (can be many)
    cur.execute(
        """CREATE TABLE IF NOT EXISTS amortisation_schedules(
                schedule_id INTEGER PRIMARY KEY AUTOINCREMENT,
                description TEXT NOT NULL
            );"""
    )

    # Fact – amortisation schedule details (amounts in *millions*)
    cur.execute(
        """CREATE TABLE IF NOT EXISTS amortisation_schedule_details(
                schedule_id      INTEGER NOT NULL,
                year             INTEGER NOT NULL,
                expense_millions REAL NOT NULL,
                PRIMARY KEY(schedule_id, year),
                FOREIGN KEY(schedule_id) REFERENCES amortisation_schedules(schedule_id)
            );"""
    )

    # Simple unit conversion table (mostly for flavour)
    cur.execute(
        """CREATE TABLE IF NOT EXISTS currency_units(
                unit   TEXT PRIMARY KEY,
                factor INTEGER NOT NULL
            );"""
    )

    conn.commit()


def seed_financial_items(conn: sqlite3.Connection) -> dict:
    """Insert a handful of financial items and return a mapping name→id"""
    items = [
        "Accumulated Amortisation",  # <- the critical one
        "Total Intangible Assets",
        "Deferred Financing Costs",
        "Goodwill",
        "PP&E – Accumulated Depreciation",
        "Long-term Debt",
        "Cash & Cash Equivalents",
    ]
    cur = conn.cursor()
    ids = {}
    for name in items:
        cur.execute("INSERT OR IGNORE INTO financial_items(item_name) VALUES(?)", (name,))
        cur.execute("SELECT item_id FROM financial_items WHERE item_name = ?", (name,))
        ids[name] = cur.fetchone()[0]
    conn.commit()
    return ids


def seed_yearly_amounts(conn: sqlite3.Connection, ids: dict):
    cur = conn.cursor()

    # Populate key fact – accumulated amortisation balance
    acc_amort = {
        2003: 420_123,
        2004: 517_444,
        2005: 646_560,  # <- crucial
    }
    for yr, amt in acc_amort.items():
        cur.execute(
            "INSERT OR REPLACE INTO yearly_amounts(year, item_id, amount_thousands) VALUES(?,?,?)",
            (yr, ids["Accumulated Amortisation"], amt),
        )

    # Add distracting/intangible asset balances
    for yr in range(2003, 2006):
        cur.execute(
            "INSERT OR REPLACE INTO yearly_amounts(year, item_id, amount_thousands) VALUES(?,?,?)",
            (yr, ids["Total Intangible Assets"], random.randint(1_500_000, 2_500_000)),
        )
        cur.execute(
            "INSERT OR REPLACE INTO yearly_amounts(year, item_id, amount_thousands) VALUES(?,?,?)",
            (yr, ids["Deferred Financing Costs"], random.randint(60_000, 95_000)),
        )
    conn.commit()


def seed_amortisation_schedules(conn: sqlite3.Connection) -> dict:
    """Insert amortisation schedules; return mapping description→id"""
    cur = conn.cursor()

    schedules = [
        "Intangible Assets Amortisation Forecast",  # the one we need
        "PP&E Depreciation Forecast",               # red herring
    ]

    ids = {}
    for desc in schedules:
        cur.execute("INSERT OR IGNORE INTO amortisation_schedules(description) VALUES(?)", (desc,))
        cur.execute("SELECT schedule_id FROM amortisation_schedules WHERE description = ?", (desc,))
        ids[desc] = cur.fetchone()[0]
    conn.commit()
    return ids


def seed_amortisation_schedule_details(conn: sqlite3.Connection, ids: dict):
    cur = conn.cursor()

    # Core schedule – intangible assets amortisation forecast (in millions)
    data_intang = {
        2006: 183.6,
        2007: 178.3,
        2008: 174.4,
        2009: 172.7,
        2010: 170.3,
    }
    for yr, exp in data_intang.items():
        cur.execute(
            "INSERT OR REPLACE INTO amortisation_schedule_details(schedule_id, year, expense_millions) "
            "VALUES (?,?,?)",
            (ids["Intangible Assets Amortisation Forecast"], yr, exp),
        )

    # Distracting schedule – PP&E depreciation forecast (random numbers)
    for yr in range(2006, 2011):
        cur.execute(
            "INSERT OR REPLACE INTO amortisation_schedule_details(schedule_id, year, expense_millions) VALUES(?,?,?)",
            (ids["PP&E Depreciation Forecast"], yr, round(random.uniform(100.0, 160.0), 1)),
        )

    conn.commit()


def seed_currency_units(conn: sqlite3.Connection):
    cur = conn.cursor()
    units = {
        "thousands": 1_000,
        "millions": 1_000_000,
    }
    for unit, factor in units.items():
        cur.execute("INSERT OR REPLACE INTO currency_units(unit, factor) VALUES(?,?)", (unit, factor))
    conn.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def generate_db(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = connect(db_path)
    try:
        create_schema(conn)
        item_ids = seed_financial_items(conn)
        seed_yearly_amounts(conn, item_ids)
        sched_ids = seed_amortisation_schedules(conn)
        seed_amortisation_schedule_details(conn, sched_ids)
        seed_currency_units(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database")
    parser.add_argument(
        "--output",
        type=str,
        required=False,
        default="synthetic_finance.db",
        help="Path to output SQLite file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()
