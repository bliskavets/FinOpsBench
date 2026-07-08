import argparse
import sqlite3
from pathlib import Path
import random
import datetime as dt

"""
Augmented synthetic database generator.
This version introduces a richer schema with multiple tables and
additional data designed to make the reasoning path longer and add
mis-direction rows that are *not* relevant to the final answer.

Schema
======
1. securities
   id             INTEGER PK
   name           TEXT
   classification TEXT   -- e.g. 'HTM', 'AFS', 'TRADING'

2. security_valuations
   id                INTEGER PK
   security_id       INTEGER  FK → securities(id)
   as_of_date        TEXT      ISO date string (YYYY-MM-DD)
   measurement_basis TEXT      'cost' | 'fair'
   amount_millions   REAL
"""

HTM_SECURITIES = [
    (1, "HTM Alpha"),
    (2, "HTM Beta"),
    (3, "HTM Gamma"),
]

NOISE_SECURITIES = [
    (4, "AFS Delta", "AFS"),
    (5, "Trading Epsilon", "TRADING"),
    (6, "HTM Old", "HTM"),          # HTM security but only historical (different date)
]

REPORT_DATE = "2009-01-30"

# Target aggregated amounts for the reporting date (must match scenario)
TARGET_COST_TOTAL = 31.4
TARGET_FAIR_TOTAL = 28.9

# We will split the target totals across the three HTM securities
HTM_SPLIT_COST = [10.5, 15.4, 5.5]
HTM_SPLIT_FAIR = [9.3, 14.2, 5.4]

assert round(sum(HTM_SPLIT_COST), 1) == TARGET_COST_TOTAL
assert round(sum(HTM_SPLIT_FAIR), 1) == TARGET_FAIR_TOTAL


def random_dates(n, start_year=2007, end_year=2010):
    """Generate *n* random ISO-formatted dates between the given years."""
    days_range = (dt.date(end_year, 12, 31) - dt.date(start_year, 1, 1)).days
    for _ in range(n):
        offset = random.randint(0, days_range)
        yield (dt.date(start_year, 1, 1) + dt.timedelta(days=offset)).isoformat()


def create_schema(cur):
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS securities (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            classification TEXT NOT NULL
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS security_valuations (
            id INTEGER PRIMARY KEY,
            security_id INTEGER NOT NULL,
            as_of_date TEXT NOT NULL,
            measurement_basis TEXT NOT NULL,  -- 'cost' or 'fair'
            amount_millions REAL NOT NULL,
            FOREIGN KEY(security_id) REFERENCES securities(id)
        );
        """
    )


def populate_data(conn):
    cur = conn.cursor()

    # 1) Insert HTM securities (needed for the answer)
    for idx, name in HTM_SECURITIES:
        cur.execute(
            "INSERT OR IGNORE INTO securities (id, name, classification) VALUES (?, ?, 'HTM')",
            (idx, name),
        )

    # 2) Insert additional noise securities
    for idx, name, cls in NOISE_SECURITIES:
        cur.execute(
            "INSERT OR IGNORE INTO securities (id, name, classification) VALUES (?, ?, ?)",
            (idx, name, cls),
        )

    # 3) Insert valuations for HTM securities – split so totals match TARGET*
    for (sec_id, _), cost, fair in zip(HTM_SECURITIES, HTM_SPLIT_COST, HTM_SPLIT_FAIR):
        cur.execute(
            """INSERT INTO security_valuations (security_id, as_of_date, measurement_basis, amount_millions)
               VALUES (?, ?, 'cost', ?);""",
            (sec_id, REPORT_DATE, cost),
        )
        cur.execute(
            """INSERT INTO security_valuations (security_id, as_of_date, measurement_basis, amount_millions)
               VALUES (?, ?, 'fair', ?);""",
            (sec_id, REPORT_DATE, fair),
        )

    # 4) Insert noise valuations (different dates / classifications)
    rnd_dates = list(random_dates(20))
    for sec_id, _, cls in NOISE_SECURITIES:
        for dt_str in random.sample(rnd_dates, 3):
            for basis in ("cost", "fair"):
                amt = round(random.uniform(1.0, 50.0), 2)
                cur.execute(
                    "INSERT INTO security_valuations (security_id, as_of_date, measurement_basis, amount_millions) VALUES (?, ?, ?, ?)",
                    (sec_id, dt_str, basis, amt),
                )

    conn.commit()


def generate_db(db_path: Path):
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    create_schema(conn.cursor())
    populate_data(conn)
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented sqlite database should be stored",
    )
    args = parser.parse_args()
    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    generate_db(db_path)


if __name__ == "__main__":
    main()
