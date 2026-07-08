import argparse
import sqlite3
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py  (Step 5)
-------------------------------------------------
This *augmented* generator builds a richer SQLite database than the minimal
version created in step 2.  The schema is intentionally decomposed into
multiple tables (3NF-ish) so that an agent has to piece information together
across several hops.  In particular:

1.  commitments            – master list of commitment categories
2.  commitment_totals      – one row per commitment category holding the total
                              undiscounted amount (all years)
3.  commitment_expirations – many-to-one table listing how much of each
                              commitment expires in a given calendar year

Extra, unrelated commitment categories are inserted to add noise and make the
search space larger.

Even though the question we ultimately care about concerns the portion of the
*standby letters of credit* that is current (expires in 2013), the answer is
**NOT** stored explicitly anywhere – it must be derived by combining the total
(from commitment_totals) with the 2013 amount (from commitment_expirations).
"""

###############################################################################
# Raw data definition
###############################################################################

# Core dataset – directly relevant to the task
CORE_DATA: Dict[str, Dict[int, float]] = {
    # commitment_type : {year : amount}
    "credit facilities": {
        2013: 0,
        2014: 0,
        2015: 1800,
        2016: 0,
        2017: 0,
        9999: 0,   # 9999 == "after 2017"
    },
    "receivables securitization facility": {
        2013: 600,
        2014: 0,
        2015: 0,
        2016: 0,
        2017: 0,
        9999: 0,
    },
    "guarantees": {
        2013: 8,
        2014: 214,
        2015: 12,
        2016: 30,
        2017: 10,
        9999: 33,
    },
    "standby letters of credit": {
        2013: 24,
        2014: 1,
        2015: 0,
        2016: 0,
        2017: 0,
        9999: 0,
    },
    "total commercial commitments": {
        2013: 632,
        2014: 215,
        2015: 1812,
        2016: 30,
        2017: 10,
        9999: 33,
    },
}

# Additional *noise* commitments that are irrelevant to the specific question
NOISE_DATA: Dict[str, Dict[int, float]] = {
    "vendor financing obligations": {
        2013: 50,
        2014: 60,
        2015: 70,
        2016: 40,
        2017: 30,
        9999: 20,
    },
    "operating lease liabilities": {
        2013: 120,
        2014: 115,
        2015: 110,
        2016: 105,
        2017: 100,
        9999: 500,
    },
}

# Merge core and noise for convenience
ALL_DATA: Dict[str, Dict[int, float]] = {**CORE_DATA, **NOISE_DATA}

###############################################################################
# Helper functions
###############################################################################

def _drop_tables(cur: sqlite3.Cursor):
    cur.executescript(
        """
        DROP TABLE IF EXISTS commitment_expirations;
        DROP TABLE IF EXISTS commitment_totals;
        DROP TABLE IF EXISTS commitments;
        """
    )


def _create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        -- Master table of commitment categories
        CREATE TABLE commitments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            commitment_type TEXT UNIQUE
        );

        -- One row per commitment holding aggregate total across all years
        CREATE TABLE commitment_totals (
            commitment_id INTEGER,
            total REAL,
            FOREIGN KEY (commitment_id) REFERENCES commitments(id)
        );

        -- Detailed expirations – many rows per commitment
        CREATE TABLE commitment_expirations (
            commitment_id INTEGER,
            year INTEGER,
            amount REAL,
            FOREIGN KEY (commitment_id) REFERENCES commitments(id)
        );
        """
    )


def _populate(cur: sqlite3.Cursor):
    # Insert into commitments and capture generated IDs
    for ctype in ALL_DATA.keys():
        cur.execute("INSERT INTO commitments (commitment_type) VALUES (?)", (ctype,))

    # Commit so that rowids are stable
    cur.connection.commit()

    # Insert totals and per-year expirations
    for ctype, year_amounts in ALL_DATA.items():
        cur.execute(
            "SELECT id FROM commitments WHERE commitment_type = ?", (ctype,)
        )
        (cid,) = cur.fetchone()

        total = sum(year_amounts.values())
        cur.execute(
            "INSERT INTO commitment_totals (commitment_id, total) VALUES (?, ?)",
            (cid, total),
        )

        rows: List[Tuple[int, int, float]] = [
            (cid, yr, amt) for yr, amt in year_amounts.items()
        ]
        cur.executemany(
            "INSERT INTO commitment_expirations (commitment_id, year, amount) VALUES (?, ?, ?)",
            rows,
        )

###############################################################################
# Entry point
###############################################################################

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _drop_tables(cur)
    _create_schema(cur)
    _populate(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
