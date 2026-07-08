import argparse
import sqlite3
from pathlib import Path
import random
from typing import List

"""
synthetic_db_generator_augmented.py
-----------------------------------
This is the *augmented* version of the synthetic-database generator.  Compared
with the baseline generator, the data model is deliberately less direct so that
an agent has to perform an additional indirection or two to obtain the final
answer.  The following schema is created:

1. schedules
   id            INTEGER PRIMARY KEY
   name          TEXT UNIQUE NOT NULL   – e.g. "expected_benefit_payments"
   description   TEXT                   – free-form meta information

2. payment_entries
   id                INTEGER PRIMARY KEY
   schedule_id       INTEGER NOT NULL    – FK → schedules(id)
   year              INTEGER NOT NULL
   amount_thousands  INTEGER NOT NULL    – amount in thousands of USD
   currency          TEXT DEFAULT 'USD'  – always USD for our purposes

(Some completely irrelevant tables are added as red-herrings to make the DB
larger and therefore a noisier search space for the agent.)

Irrelevant tables:
  • currency_rates      (year, currency, rate)
  • macro_economic_ind  (year, gdp_growth, inflation)
"""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _ensure_parent(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)


def _drop_if_exists(path: Path):
    if path.exists():
        path.unlink()


# ---------------------------------------------------------------------------
# Core generator
# ---------------------------------------------------------------------------

def generate_db(output_path: Path):
    _ensure_parent(output_path)
    _drop_if_exists(output_path)

    conn = sqlite3.connect(str(output_path))
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Create schema
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE schedules (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE payment_entries (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            schedule_id       INTEGER NOT NULL,
            year              INTEGER NOT NULL,
            amount_thousands  INTEGER NOT NULL,
            currency          TEXT DEFAULT 'USD',
            FOREIGN KEY (schedule_id) REFERENCES schedules(id)
        );

        -- Completely irrelevant / noise tables --------------------------------
        CREATE TABLE currency_rates (
            year      INTEGER,
            currency  TEXT,
            rate      REAL,
            PRIMARY KEY (year, currency)
        );

        CREATE TABLE macro_economic_ind (
            year          INTEGER PRIMARY KEY,
            gdp_growth    REAL,
            inflation     REAL
        );
        """
    )

    # ---------------------------------------------------------------------
    # Populate reference (irrelevant) data – purely distractors
    # ---------------------------------------------------------------------
    _populate_currency_rates(cur)
    _populate_macro_indicators(cur)

    # ---------------------------------------------------------------------
    # Populate schedules and payment entries that DO matter
    # ---------------------------------------------------------------------
    schedules = [
        ("expected_benefit_payments", "Projected benefit payments extracted from 10-K"),
        ("retirement_obligations", "Defined benefit pension obligations"),
        ("health_claims", "Projected health insurance claim payments")
    ]
    cur.executemany("INSERT INTO schedules (name, description) VALUES (?, ?);", schedules)

    # Fetch back the schedule IDs so that we can use the real PKs
    cur.execute("SELECT id, name FROM schedules;")
    schedule_id_map = {name: sid for sid, name in cur.fetchall()}

    # Expected benefit payments (the ONLY schedule relevant to the answer)
    benefit_rows = [
        (schedule_id_map["expected_benefit_payments"], 2007, 117, "USD"),
        (schedule_id_map["expected_benefit_payments"], 2008, 140, "USD"),
        (schedule_id_map["expected_benefit_payments"], 2009, 203, "USD"),
        (schedule_id_map["expected_benefit_payments"], 2010, 263, "USD"),
        (schedule_id_map["expected_benefit_payments"], 2011, 328, "USD"),
    ]

    # Distractor schedules: retirement obligations & health claims
    random.seed(42)
    retirement_rows = _random_rows(schedule_id_map["retirement_obligations"], 2005, 2015, 50, 100)
    health_rows     = _random_rows(schedule_id_map["health_claims"], 2005, 2015, 80, 180)

    # Insert everything
    cur.executemany(
        "INSERT INTO payment_entries (schedule_id, year, amount_thousands, currency) VALUES (?,?,?,?);",
        benefit_rows + retirement_rows + health_rows,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
#  Extras (noise tables generation)
# ---------------------------------------------------------------------------

def _populate_currency_rates(cur):
    for yr in range(2000, 2021):
        for ccy, base in [("USD", 1.0), ("EUR", 0.9), ("JPY", 110.0)]:
            noise = random.uniform(-0.05, 0.05)
            cur.execute(
                "INSERT INTO currency_rates (year, currency, rate) VALUES (?,?,?);",
                (yr, ccy, round(base * (1 + noise), 4)),
            )


def _populate_macro_indicators(cur):
    for yr in range(2000, 2021):
        gdp = random.uniform(1.0, 4.5)
        infl = random.uniform(1.0, 3.5)
        cur.execute(
            "INSERT INTO macro_economic_ind (year, gdp_growth, inflation) VALUES (?,?,?);",
            (yr, round(gdp, 2), round(infl, 2)),
        )


# ---------------------------------------------------------------------------
#  Helper for fake rows
# ---------------------------------------------------------------------------

def _random_rows(schedule_id: int, start_y: int, end_y: int, lo: int, hi: int) -> List[tuple]:
    rows = []
    for yr in range(start_y, end_y + 1):
        rows.append((schedule_id, yr, random.randint(lo, hi), "USD"))
    return rows


# ---------------------------------------------------------------------------
# CLI wrapper
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the sqlite DB will be written",
    )
    args = parser.parse_args()

    generate_db(Path(args.output))


if __name__ == "__main__":
    main()
