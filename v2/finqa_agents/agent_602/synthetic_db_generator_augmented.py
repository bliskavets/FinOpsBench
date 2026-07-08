import argparse
import os
import sqlite3
from random import randint, uniform

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a *richer* SQLite schema than the initial version.  The goal is to
make tool-based reasoning harder (more tables / many irrelevant rows)
while **still** preserving a clear path to obtain the number required by
the benchmark.

Schema (high-level)
===================
1. reporting_periods
   + period_id  INTEGER  PRIMARY KEY
   + year       INTEGER  -- e.g. 2010
   + label      TEXT     -- e.g. "FY" or "Q1"
   + is_audited INTEGER  -- 0/1 flag (noise)

2. risk_measure_types
   + measure_type_id INTEGER PRIMARY KEY
   + name            TEXT UNIQUE  -- e.g. "carrying_value"

3. derivative_credit_risk_measures
   + measure_id        INTEGER PRIMARY KEY
   + period_id         INTEGER REFERENCES reporting_periods(period_id)
   + measure_type_id   INTEGER REFERENCES risk_measure_types(measure_type_id)
   + amount_millions   INTEGER  -- stored in *millions*

4. collateral_movements   (pure distraction)
   + collat_id   INTEGER PRIMARY KEY
   + period_id   INTEGER
   + direction   TEXT      -- "received" / "posted"
   + amount_mm   INTEGER   -- millions

Only a subset of rows inside `derivative_credit_risk_measures` are useful
(the ones whose risk_measure_type == "carrying_value").  Everything else
is filler.

Data population
===============
• For 4 fiscal-year periods (2007-2010) we load *carrying_value* amounts
  that match the narrative ➜ required answer still 80 481 (millions).
• For each period we also generate 3-5 noise measures, plus 8 collateral
  rows – all random values unrelated to the task.
"""

CARRYING_VALUES = {
    2010: 80481,
    2009: 80210,
    2008: 69219,
    2007: 60125,
}

NOISE_MEASURE_TYPES = [
    "gross_fair_value",
    "netting_adjustment",
    "cash_collateral",
    "liquidity_risk",
]


def create_db(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    #  Table creation
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE reporting_periods (
            period_id   INTEGER PRIMARY KEY,
            year        INTEGER NOT NULL,
            label       TEXT    NOT NULL,
            is_audited  INTEGER NOT NULL DEFAULT 1
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE risk_measure_types (
            measure_type_id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE derivative_credit_risk_measures (
            measure_id INTEGER PRIMARY KEY,
            period_id INTEGER NOT NULL,
            measure_type_id INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY(period_id) REFERENCES reporting_periods(period_id),
            FOREIGN KEY(measure_type_id) REFERENCES risk_measure_types(measure_type_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE collateral_movements (
            collat_id INTEGER PRIMARY KEY,
            period_id INTEGER NOT NULL,
            direction TEXT NOT NULL,
            amount_mm INTEGER NOT NULL,
            FOREIGN KEY(period_id) REFERENCES reporting_periods(period_id)
        );
        """
    )

    # ------------------------------------------------------------------
    #  Insert measure types
    # ------------------------------------------------------------------
    all_measure_names = ["carrying_value"] + NOISE_MEASURE_TYPES
    cur.executemany(
        "INSERT INTO risk_measure_types(name) VALUES (?);",
        [(name,) for name in all_measure_names],
    )

    # Build a lookup from name -> id
    cur.execute("SELECT measure_type_id, name FROM risk_measure_types;")
    type_lookup = {name: mtid for mtid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    #  Insert periods & data
    # ------------------------------------------------------------------
    period_id = 1
    for yr in sorted(CARRYING_VALUES.keys()):
        cur.execute(
            "INSERT INTO reporting_periods(period_id, year, label, is_audited) VALUES (?, ?, 'FY', 1);",
            (period_id, yr),
        )

        # Insert the *useful* carrying-value measure
        cur.execute(
            """
            INSERT INTO derivative_credit_risk_measures(period_id, measure_type_id, amount_millions)
            VALUES (?, ?, ?);
            """,
            (period_id, type_lookup["carrying_value"], CARRYING_VALUES[yr]),
        )

        # Insert some NOISE measures for that period
        for nm in NOISE_MEASURE_TYPES:
            random_noise = randint(600000, 1600000)  # looks big – like gross fair values
            cur.execute(
                "INSERT INTO derivative_credit_risk_measures(period_id, measure_type_id, amount_millions) VALUES (?, ?, ?);",
                (period_id, type_lookup[nm], random_noise),
            )

        # Also add a handful of collateral rows (irrelevant)
        for _ in range(8):
            direction = "received" if uniform(0, 1) < 0.5 else "posted"
            amt = randint(100, 20000)
            cur.execute(
                "INSERT INTO collateral_movements(period_id, direction, amount_mm) VALUES (?, ?, ?);",
                (period_id, direction, amt),
            )

        period_id += 1

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB with extra noise tables.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Where to store the SQLite database")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
