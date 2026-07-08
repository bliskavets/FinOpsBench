import argparse
import os
import sqlite3
from typing import List, Tuple

############################################################
# Synthetic *augmented* database generator.
#
# The goal of this version is to produce a noticeably more
# elaborate schema than the one used in the “minimal” set-up
# while still keeping the answer to the target question
# (percentage decline in asbestos cases from 2009 to 2010)
# discoverable – albeit through a slightly longer reasoning
# chain.
############################################################


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _ensure_dir(path: str) -> None:
    """Create *path*’s parent directory if it does not yet exist."""
    dirname = os.path.dirname(os.path.abspath(path))
    if dirname and not os.path.exists(dirname):
        os.makedirs(dirname, exist_ok=True)


def _insert_many(cur: sqlite3.Cursor, stmt: str, rows: List[Tuple]):
    """Helper for bulk inserts."""
    cur.executemany(stmt, rows)


# ---------------------------------------------------------------------------
# Database creation logic
# ---------------------------------------------------------------------------

def create_augmented_db(db_path: str) -> None:
    """Create a richer SQLite database for the synthetic scenario."""
    _ensure_dir(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ────────────────────────────────────────────────────────────────────
    # Main table – granular yearly asbestos-case activity data.
    #
    #  • starting_cases  … number of cases pending at *start* of year
    #  • adjustments     … bookkeeping changes (+/-) that are not new filings
    #  • new_cases       … cases filed in that year
    #  • resolved_cases  … cases taken off the books that year (positive int)
    #
    # The pending cases at the end of a year can therefore be derived via:
    #   ending = starting + adjustments + new_cases − resolved_cases
    # ────────────────────────────────────────────────────────────────────
    cur.execute("DROP TABLE IF EXISTS asbestos_case_activity;")
    cur.execute(
        """
        CREATE TABLE asbestos_case_activity (
            year            INTEGER PRIMARY KEY,
            starting_cases  INTEGER NOT NULL,
            adjustments     INTEGER NOT NULL,
            new_cases       INTEGER NOT NULL,
            resolved_cases  INTEGER NOT NULL
        );
        """
    )

    asbestos_rows = [
        #  year  start  adj  new  resolved
        (2007,   450,    5,  40,  20),
        (2008,   500,   10,  60,  20),   # end-2008 ⇒ 550
        (2009,   550,    2,  18,  44),   # end-2009 ⇒ 526  (TARGET 1)
        (2010,   526,    2,  41,  70),   # end-2010 ⇒ 499  (TARGET 2)
        (2011,   499,   -1,  30,  60),   # some noise data for extra distraction
    ]

    _insert_many(
        cur,
        "INSERT INTO asbestos_case_activity VALUES (?,?,?,?,?);",
        asbestos_rows,
    )

    # ────────────────────────────────────────────────────────────────────
    # Distraction / flavour tables – not required to answer the question
    # but useful for increasing schema complexity.
    # ────────────────────────────────────────────────────────────────────

    cur.execute("DROP TABLE IF EXISTS lawsuits;")
    cur.execute(
        """
        CREATE TABLE lawsuits (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            category      TEXT NOT NULL,
            counterparty  TEXT NOT NULL,
            year_filed    INTEGER NOT NULL,
            settlement    REAL    NOT NULL    -- settlement amount in million USD
        );
        """
    )

    lawsuits_rows = [
        ("environmental", "EPA",     2009, 12.5),
        ("patent",        "Acme Co", 2010,  8.0),
        ("contract",      "Globex",  2011,  3.1),
        ("asbestos",      "Doe",     2008,  4.7),
    ]
    _insert_many(
        cur,
        "INSERT INTO lawsuits (category, counterparty, year_filed, settlement) VALUES (?,?,?,?);",
        lawsuits_rows,
    )

    cur.execute("DROP TABLE IF EXISTS economic_indicators;")
    cur.execute(
        """
        CREATE TABLE economic_indicators (
            year              INTEGER NOT NULL,
            indicator         TEXT    NOT NULL,
            value             REAL    NOT NULL,
            PRIMARY KEY (year, indicator)
        );
        """
    )

    indicators_rows = [
        (2010, "gdp_growth",  2.6),
        (2010, "inflation",   1.6),
        (2009, "gdp_growth", -2.5),
        (2009, "inflation",   2.7),
    ]
    _insert_many(
        cur,
        "INSERT INTO economic_indicators VALUES (?,?,?);",
        indicators_rows,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output path for the generated SQLite database.",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)
