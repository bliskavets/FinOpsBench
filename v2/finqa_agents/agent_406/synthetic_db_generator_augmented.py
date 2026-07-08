import argparse
import os
import sqlite3
from datetime import datetime

"""
Synthetic Database Generator (Augmented Version)
================================================
This version builds a richer schema than the minimal database used in the
non-augmented environment.  The goal is to make the path toward answering the
question more involved while still keeping the correct answer reachable.

Schema
------
1. hedges
   • hedge_id       INTEGER PRIMARY KEY
   • designation    TEXT        -- e.g. "cash_flow", "fair_value", "net_investment"
   • hedge_name     TEXT        -- human readable label
   • active         INTEGER     -- 1 = active, 0 = closed / inactive (noise)
   • inception_date TEXT        -- ISO date string (noise)

2. hedge_valuations
   • id             INTEGER PRIMARY KEY
   • hedge_id       INTEGER      -- FK → hedges.hedge_id
   • year           INTEGER
   • fair_value_million REAL     -- Estimated FV *asset* (+) or *liability* (−) in USD millions
   • FOREIGN KEY (hedge_id) REFERENCES hedges(hedge_id)

Data Rationale
--------------
• Two *cash-flow* hedges (IDs 1 & 2) whose combined fair value per year equals
  the figures mentioned in the scenario (5.2 for 2005 and 4.9 for 2006).  These
  are required for the correct answer.
• Several additional hedges of other designations plus some inactive records
  are inserted as distractors.
• Valuations for extra years (2004, 2007) add further clutter so that an agent
  must filter both by designation **and** by year.
"""

###############################################################################
# Helpers
###############################################################################

def ensure_dir(path: str):
    parent = os.path.dirname(path) or "."
    os.makedirs(parent, exist_ok=True)


def connect(db_path: str) -> sqlite3.Connection:
    ensure_dir(db_path)
    return sqlite3.connect(db_path)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS hedges (
            hedge_id      INTEGER PRIMARY KEY,
            designation   TEXT NOT NULL,
            hedge_name    TEXT NOT NULL,
            active        INTEGER NOT NULL,
            inception_date TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS hedge_valuations (
            id                 INTEGER PRIMARY KEY,
            hedge_id           INTEGER NOT NULL,
            year               INTEGER NOT NULL,
            fair_value_million REAL NOT NULL,
            FOREIGN KEY (hedge_id) REFERENCES hedges (hedge_id)
        )
        """
    )
    conn.commit()


def insert_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Insert hedge master records
    # ------------------------------------------------------------------
    hedges_master = [
        # hedge_id, designation, name, active, inception_date
        (1, "cash_flow",     "USD LIBOR Swap – Series A", 1, "2004-03-15"),
        (2, "cash_flow",     "USD LIBOR Swap – Series B", 1, "2005-04-11"),
        (3, "fair_value",    "EUR Interest-Rate Swap",     1, "2003-07-01"),
        (4, "net_investment","JPY Net-Investment Hedge",   1, "2002-01-20"),
        (5, "cash_flow",     "Inactive Cash-Flow Hedge",   0, "2001-05-09"),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO hedges (hedge_id, designation, hedge_name, active, inception_date) VALUES (?,?,?,?,?)",
        hedges_master,
    )

    # ------------------------------------------------------------------
    # Valuations — core data for IDs 1 & 2 (cash-flow hedges) plus distractors
    # ------------------------------------------------------------------
    valuations = [
        # id autogen => use NULL placeholder
        #  hedge_id, year, fair_value_million
        # --- CASH-FLOW HEDGES (relevant) ---
        (1, 2005, 2.0),  # hedge 1
        (1, 2006, 1.8),
        (2, 2005, 3.2),  # hedge 2
        (2, 2006, 3.1),
        # Extra years (noise)
        (1, 2004, 1.9),
        (1, 2007, 1.7),
        (2, 2004, 2.9),
        (2, 2007, 3.0),
        # --- OTHER DESIGNATIONS (noise) ---
        (3, 2005, 1.1),
        (3, 2006, 1.2),
        (4, 2005, 0.5),
        (4, 2006, 0.4),
        # Inactive hedge valuations (also noise)
        (5, 2005, 0.8),
        (5, 2006, 0.6),
    ]

    cur.executemany(
        "INSERT INTO hedge_valuations (hedge_id, year, fair_value_million) VALUES (?,?,?)",
        valuations,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser("Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database file will be written.",
    )
    args = parser.parse_args()

    conn = connect(args.output)
    try:
        create_schema(conn)
        insert_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()