import argparse
import os
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script produces a more elaborate SQLite database than the minimal one built
in `synthetic_db_generator.py`.  The goal is to increase the reasoning depth
required to answer the task while *still* keeping the correct answer reachable.

Schema produced
===============
1. share_awards
   --------------
   award_id        INTEGER  PRIMARY KEY
   year            INTEGER  -- calendar year in which the award was granted
   description     TEXT     -- free-text description (irrelevant for the task)

2. grant_date_valuations
   ----------------------
   valuation_id    INTEGER  PRIMARY KEY
   award_id        INTEGER  -- FK → share_awards.award_id
   fair_value      REAL     -- $ value of the specific award on grant date

3. employee_purchases   (IRRELEVANT distraction table)
   -------------------
   purchase_id     INTEGER  PRIMARY KEY
   employee_id     INTEGER
   year            INTEGER
   amount_spent    REAL

4. macro_market_data    (IRRELEVANT distraction table)
   ------------------
   year            INTEGER  PRIMARY KEY
   volatility_pct  REAL
   sp500_return_pct REAL

How the correct numbers surface
===============================
For 2006 and 2007 we create **three** distinct awards each.  Their individual
fair-value numbers are chosen such that their *arithmetic mean* reproduces the
weighted-average grant-date fair-values mentioned in the scenario text:

    2006 → mean = 36.0  (values: 30, 36, 42)
    2007 → mean = 45.0  (values: 40, 45, 50)

Additional awards for 2005, 2008, 2009 … are inserted to make the DB larger and
introduce potential distraction paths for an agent.
"""

def _ensure_dir(path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

###############################################################################
#                          DATA GENERATION HELPERS                            #
###############################################################################

def _insert_awards(cur: sqlite3.Cursor, data: List[Tuple[int, List[float]]]):
    """Insert awards and their valuations.

    Parameters
    ----------
    cur : sqlite3.Cursor
    data : list of tuples
        Each tuple: (year, list_of_fair_values_for_that_year)
    """
    for year, fair_values in data:
        for idx, fv in enumerate(fair_values, start=1):
            # Generate a deterministic award_id (year * 100 + running index)
            award_id = year * 100 + idx
            description = f"Synthetic award {award_id} for year {year}"
            cur.execute(
                "INSERT INTO share_awards (award_id, year, description) VALUES (?, ?, ?);",
                (award_id, year, description),
            )
            cur.execute(
                "INSERT INTO grant_date_valuations (award_id, fair_value) VALUES (?, ?);",
                (award_id, fv),
            )

###############################################################################
#                                MAIN BUILDER                                #
###############################################################################

def build_database(db_path: str):
    _ensure_dir(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop tables if they already exist – idempotent generation
    cur.executescript(
        """
        DROP TABLE IF EXISTS macro_market_data;
        DROP TABLE IF EXISTS employee_purchases;
        DROP TABLE IF EXISTS grant_date_valuations;
        DROP TABLE IF EXISTS share_awards;
        """
    )

    # --- Create tables -------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE share_awards (
            award_id    INTEGER PRIMARY KEY,
            year        INTEGER,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE grant_date_valuations (
            valuation_id INTEGER PRIMARY KEY AUTOINCREMENT,
            award_id     INTEGER,
            fair_value   REAL,
            FOREIGN KEY (award_id) REFERENCES share_awards(award_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE employee_purchases (
            purchase_id  INTEGER PRIMARY KEY,
            employee_id  INTEGER,
            year         INTEGER,
            amount_spent REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE macro_market_data (
            year              INTEGER PRIMARY KEY,
            volatility_pct    REAL,
            sp500_return_pct  REAL
        );
        """
    )

    # --- Populate the core tables ------------------------------------------
    core_award_data = [
        # year,  list of individual grant-date fair values for that year
        (2006, [30.0, 36.0, 42.0]),  # mean = 36.0
        (2007, [40.0, 45.0, 50.0]),  # mean = 45.0
        # extra years (noise)
        (2005, [25.0, 28.0, 32.0]),
        (2008, [46.0, 48.0, 52.0]),
        (2009, [38.0, 41.0, 43.0]),
    ]
    _insert_awards(cur, core_award_data)

    # --- Populate distraction tables ---------------------------------------
    # employee purchases (dummy entries)
    for purchase_id in range(1, 21):
        cur.execute(
            "INSERT INTO employee_purchases (purchase_id, employee_id, year, amount_spent) VALUES (?, ?, ?, ?);",
            (purchase_id, 1000 + purchase_id, 2005 + purchase_id % 6, round(500 + 25 * purchase_id, 2)),
        )

    # macro market data (dummy entries)
    for yr in range(2004, 2011):
        cur.execute(
            "INSERT INTO macro_market_data (year, volatility_pct, sp500_return_pct) VALUES (?, ?, ?);",
            (yr, round(15 + (yr % 5) * 2.3, 2), round(-5 + (yr % 7) * 3.1, 2)),
        )

    conn.commit()
    conn.close()

###############################################################################
#                                 CLI ENTRY                                  #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB for the task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be written.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
