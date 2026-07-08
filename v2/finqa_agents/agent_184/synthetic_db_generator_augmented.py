import argparse
import os
import sqlite3
from typing import List, Tuple

"""
This *augmented* synthetic-database generator builds a noticeably richer schema
(and additional noise) than the minimal version.  The core facts required to
answer the target question are **still present**, but they now reside in
different tables and are split across multiple rows so that an agent must
perform extra hops (e.g., summing quarterly figures or computing an adjusted
metric) to recover them.

Schema overview
---------------
1. cash_flow_raw
   -----------------------------
   year   INTEGER  PRIMARY KEY
   cash_from_operations REAL  (GAAP operating cash-flow, in millions)

2. receivables_securitization
   ------------------------------------------
   year     INTEGER
   quarter  TEXT      ("Q1", "Q2", …)
   amount   REAL      (millions)

   PRIMARY KEY (year, quarter)
   – For each year, the facility amount is split into quarterly drawings.  For
     2010: 90 + 110 + 100 + 100 = 400.

3. miscellany_metrics   ← purely distractor/noise data
   ------------------------------------------
   year    INTEGER
   metric  TEXT
   value   REAL
   PRIMARY KEY (year, metric)

   Contains rows like dividends, CAPEX, etc.

An agent now needs to:
  • read GAAP operating cash (4105) from cash_flow_raw,
  • aggregate the four receivables-securitization rows (400 total),
  • compute the *adjusted* cash provided by operations (4105 + 400 = 4505),
  • finally calculate 400 / 4505 ≈ 8.9 %.
"""

def create_augmented_database(db_path: str):
    # Start fresh every time
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Table 1: raw cash-flow (GAAP)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE cash_flow_raw (
            year INTEGER PRIMARY KEY,
            cash_from_operations REAL NOT NULL
        );
        """
    )

    cash_flow_rows: List[Tuple[int, float]] = [
        (2010, 4105.0),
        (2009, 3204.0),
        (2008, 4044.0),
        # Noise years
        (2011, 4500.0),
        (2012, 4700.0),
    ]
    cur.executemany("INSERT INTO cash_flow_raw (year, cash_from_operations) VALUES (?, ?);", cash_flow_rows)

    # ------------------------------------------------------------------
    # Table 2: receivables securitization – split by quarter
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE receivables_securitization (
            year INTEGER NOT NULL,
            quarter TEXT NOT NULL,
            amount REAL NOT NULL,
            PRIMARY KEY (year, quarter)
        );
        """
    )

    securitization_rows: List[Tuple[int, str, float]] = [
        # 2010 details (adds up to 400)
        (2010, "Q1", 90.0),
        (2010, "Q2", 110.0),
        (2010, "Q3", 100.0),
        (2010, "Q4", 100.0),

        # 2009 details (adds up to 184)
        (2009, "Q1", 40.0),
        (2009, "Q2", 50.0),
        (2009, "Q3", 45.0),
        (2009, "Q4", 49.0),

        # 2008 (single draw)
        (2008, "Q1", 16.0),

        # Noise year 2011 – should entice an agent but irrelevant
        (2011, "Q1", 105.0),
        (2011, "Q2", 95.0),
        (2011, "Q3", 110.0),
        (2011, "Q4", 90.0),
    ]
    cur.executemany(
        "INSERT INTO receivables_securitization (year, quarter, amount) VALUES (?, ?, ?);",
        securitization_rows,
    )

    # ------------------------------------------------------------------
    # Table 3: miscellany metrics (pure distractors)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE miscellany_metrics (
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )

    misc_rows: List[Tuple[int, str, float]] = [
        (2010, "dividends_paid", 602.0),
        (2010, "capex", 2488.0),
        (2010, "free_cash_flow", 1415.0),
        (2010, "share_repurchase", 500.0),  # fake noise
        (2009, "dividends_paid", 544.0),
        (2008, "dividends_paid", 481.0),
        (2011, "capex", 2600.0),
    ]
    cur.executemany("INSERT INTO miscellany_metrics (year, metric, value) VALUES (?, ?, ?);", misc_rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created/overwritten",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
