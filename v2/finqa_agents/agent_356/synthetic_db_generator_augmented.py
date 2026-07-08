import argparse
import sqlite3
import os
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This generator creates a *richer* SQLite database that models collateral / termination
payments which could have been called upon various credit-rating agency downgrades.

Compared with the minimal version, the augmented DB introduces the following entities:
    • agencies               – the major rating agencies we want to track (and a few distractors)
    • rating_notches         – possible downgrade severities (1-notch, 2-notch …)
    • downgrade_impacts      – granular collateral impacts per (year, agency, notch_level)

Extra rows and a non-major agency (Fitch) are added to increase the cognitive load for an
agent.  The *correct* figures for the task correspond to the *major* agencies (Moody's and
S&P) only, while Fitch’s data act as noise.
"""

###############################################################################
# Helper functions
###############################################################################

def _execute_script(conn: sqlite3.Connection, script: str):
    """Run a multi-statement SQL script (helper for schema creation)."""
    conn.executescript(script)


def _insert_many(conn: sqlite3.Connection, sql: str, rows: List[Tuple]):
    """Bulk-insert convenience wrapper."""
    conn.executemany(sql, rows)


###############################################################################
# Main DB generation logic
###############################################################################

def create_augmented_db(db_path: str):
    # If the DB already exists, delete it for idempotency of successive runs
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)

    # ---------------------------------------------------------------------
    # 1) Schema definition
    # ---------------------------------------------------------------------
    schema_sql = """
    PRAGMA foreign_keys = ON;

    CREATE TABLE agencies (
        agency_id      INTEGER PRIMARY KEY,
        name           TEXT NOT NULL UNIQUE,
        is_major       INTEGER NOT NULL DEFAULT 1  -- 1 = Moody's / S&P; 0 = other (e.g., Fitch)
    );

    CREATE TABLE rating_notches (
        notch_id       INTEGER PRIMARY KEY,        -- 1, 2, ...
        description    TEXT NOT NULL
    );

    CREATE TABLE downgrade_impacts (
        year           INTEGER NOT NULL,
        agency_id      INTEGER NOT NULL,
        notch_id       INTEGER NOT NULL,
        payment_millions INTEGER NOT NULL,
        PRIMARY KEY (year, agency_id, notch_id),
        FOREIGN KEY (agency_id)   REFERENCES agencies(agency_id),
        FOREIGN KEY (notch_id)    REFERENCES rating_notches(notch_id)
    );
    """
    _execute_script(conn, schema_sql)

    # ---------------------------------------------------------------------
    # 2) Seed basic reference data (agencies & notch levels)
    # ---------------------------------------------------------------------
    agencies = [
        (1, "Moody's", 1),
        (2, "S&P",      1),
        (3, "Fitch",    0),   # non-major agency – noise
    ]
    _insert_many(
        conn,
        "INSERT INTO agencies (agency_id, name, is_major) VALUES (?, ?, ?);",
        agencies,
    )

    notches = [
        (1, "One-notch downgrade"),
        (2, "Two-notch downgrade"),
    ]
    _insert_many(
        conn,
        "INSERT INTO rating_notches (notch_id, description) VALUES (?, ?);",
        notches,
    )

    # ---------------------------------------------------------------------
    # 3) Insert granular downgrade impact data
    #    Values crafted so that SUM over major agencies == official totals
    # ---------------------------------------------------------------------
    impacts = [
        # year, agency_id, notch_id, payment_millions
        # --- 2012 ---------------------------------------------------------
        (2012, 1, 1, 780),   # Moody's – one-notch
        (2012, 2, 1, 754),   # S&P     – one-notch  => total majors 1534
        (2012, 3, 1, 100),   # Fitch   – noise      => makes bigger grand total

        (2012, 1, 2, 1250),  # Moody's – two-notch
        (2012, 2, 2, 1250),  # S&P     – two-notch => total majors 2500
        (2012, 3, 2, 150),   # Fitch   – noise

        # --- 2013 ---------------------------------------------------------
        (2013, 1, 1, 470),   # Moody's – one-notch
        (2013, 2, 1, 441),   # S&P     – one-notch => 911
        (2013, 3, 1, 75),

        (2013, 1, 2, 1550),  # Moody's – two-notch
        (2013, 2, 2, 1439),  # S&P     – two-notch => 2989
        (2013, 3, 2, 200),

        # Additional years to further obscure relevant slice --------------
        (2011, 1, 1, 600),
        (2011, 2, 1, 590),
        (2011, 1, 2, 1400),
        (2011, 2, 2, 1380),
    ]

    _insert_many(
        conn,
        """
        INSERT INTO downgrade_impacts (year, agency_id, notch_id, payment_millions)
        VALUES (?, ?, ?, ?);
        """,
        impacts,
    )

    conn.commit()
    conn.close()


###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate a richer synthetic finance SQLite database (augmented version)"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
