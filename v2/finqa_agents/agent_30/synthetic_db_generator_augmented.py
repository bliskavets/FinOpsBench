"""synthetic_db_generator_augmented.py
Creates a *richer* SQLite database for the Fidelity National Information
Services scenario.  The schema intentionally spreads the information
needed to answer the question across multiple tables / rows so that an
agent must perform a multi-hop reasoning chain (e.g., fetch individual
components, aggregate them, then compute change).

Schema (augmented version)
-------------------------------------------------------------
1. receivable_components
       year        INTEGER   -- fiscal year (e.g. 2016)
       component   TEXT      -- 'billed' | 'unbilled' | 'allowance' | ...
       amount      REAL      -- amount in *millions* of USD
   PRIMARY KEY (year, component)

   Only the *billed* and *unbilled* rows are required to reconstruct the
   gross "total trade receivables" figure for each year, but we also
   insert distraction rows (allowances, other years) to increase
   complexity.

2. fx_rates   (distractor – never used by the golden solution)
       currency   TEXT
       year       INTEGER
       rate_to_usd REAL
   PRIMARY KEY (currency, year)
-------------------------------------------------------------
"""

import argparse
import sqlite3
from pathlib import Path
from random import uniform, randint

###############################################################################
# Helpers
###############################################################################

def _create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS receivable_components (
            year       INTEGER NOT NULL,
            component  TEXT    NOT NULL,
            amount     REAL    NOT NULL,
            PRIMARY KEY (year, component)
        );

        CREATE TABLE IF NOT EXISTS fx_rates (
            currency    TEXT    NOT NULL,
            year        INTEGER NOT NULL,
            rate_to_usd REAL    NOT NULL,
            PRIMARY KEY (currency, year)
        );
        """
    )


def _populate_receivable_components(cur: sqlite3.Cursor):
    # Ground-truth figures for the task (in millions USD)
    TARGET_DATA = {
        2015: {"billed": 1546.0, "unbilled": 201.0, "allowance": -16.0},
        2016: {"billed": 1452.0, "unbilled": 228.0, "allowance": -41.0},
    }

    # Add some distracting years with random but reasonable numbers
    DISTRACTOR_YEARS = [2014, 2017]
    for yr in DISTRACTOR_YEARS:
        TARGET_DATA[yr] = {
            "billed": round(uniform(1300, 1700), 1),
            "unbilled": round(uniform(150, 300), 1),
            "allowance": -round(uniform(10, 50), 1),
        }

    rows = []
    for year, parts in TARGET_DATA.items():
        for comp, amt in parts.items():
            rows.append((year, comp, amt))

    cur.executemany(
        "INSERT OR REPLACE INTO receivable_components (year, component, amount)"
        " VALUES (?, ?, ?);",
        rows,
    )


def _populate_fx_rates(cur: sqlite3.Cursor):
    # Pure noise table – rates are not needed for the task
    currencies = ["EUR", "GBP", "INR", "JPY"]
    for year in range(2014, 2018):
        for ccy in currencies:
            rate = round(uniform(0.5, 1.5), 4)  # dummy numbers
            cur.execute(
                "INSERT OR REPLACE INTO fx_rates (currency, year, rate_to_usd)"
                " VALUES (?, ?, ?);",
                (ccy, year, rate),
            )


def build_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # Start fresh every run

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _populate_receivable_components(cur)
    _populate_fx_rates(cur)

    conn.commit()
    conn.close()


###############################################################################
# CLI Entrypoint
###############################################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB should be written",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
