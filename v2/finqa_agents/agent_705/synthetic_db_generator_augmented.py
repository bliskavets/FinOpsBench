import argparse
import os
import sqlite3
from typing import List, Tuple


###############################################################################
# Synthetic *augmented* finance database generator
#
# This file purposefully builds a database that is more complex than the one
# used in the "minimal" environment.  The schema is split in multiple tables
# and contains additional, distracting data so that the useful information (the
# ARS fair-values for 2008 and 2009) is still present but hidden behind a few
# extra hops.
###############################################################################

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _create_connection(db_path: str) -> sqlite3.Connection:
    """Create or open a SQLite database file."""
    return sqlite3.connect(db_path)


def _exec_many(cursor: sqlite3.Cursor, sql: str, data: List[Tuple]):
    """Convenience wrapper around executemany."""
    cursor.executemany(sql, data)


# ---------------------------------------------------------------------------
# Schema creation
# ---------------------------------------------------------------------------

def _initialise_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1) Securities master table ------------------------------------------------
    cur.execute("DROP TABLE IF EXISTS securities;")
    cur.execute(
        """
        CREATE TABLE securities (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            security_name TEXT NOT NULL UNIQUE,
            category      TEXT NOT NULL       -- e.g. "Fixed Income", "Equity" …
        );
        """
    )

    # 2) Year-end fair value per security --------------------------------------
    cur.execute("DROP TABLE IF EXISTS fair_value_yearly;")
    cur.execute(
        """
        CREATE TABLE fair_value_yearly (
            security_id          INTEGER NOT NULL,
            fiscal_year          INTEGER NOT NULL,
            fair_value_millions  REAL    NOT NULL,
            PRIMARY KEY (security_id, fiscal_year),
            FOREIGN KEY (security_id) REFERENCES securities(id)
        );
        """
    )

    # 3) Optional – miscellaneous attributes to add noise ----------------------
    cur.execute("DROP TABLE IF EXISTS security_attributes;")
    cur.execute(
        """
        CREATE TABLE security_attributes (
            security_id INTEGER NOT NULL,
            attribute   TEXT    NOT NULL,
            value       TEXT    NOT NULL,
            FOREIGN KEY (security_id) REFERENCES securities(id)
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def _populate_securities(cur: sqlite3.Cursor):
    securities_rows = [
        ("Auction-Rate Securities", "Fixed Income"),
        ("Corporate Bonds", "Fixed Income"),
        ("Municipal Bonds", "Fixed Income"),
        ("Mortgage-Backed Securities", "Fixed Income"),
        ("Tech Growth ETF", "Equity"),            # distractor
        ("Healthcare Value Fund", "Equity"),       # distractor
    ]

    _exec_many(
        cur,
        "INSERT INTO securities (security_name, category) VALUES (?, ?);",
        securities_rows,
    )


def _populate_fair_values(cur: sqlite3.Cursor):
    # Helper to map name → id that has just been inserted.
    cur.execute("SELECT id, security_name FROM securities;")
    name_to_id = {row[1]: row[0] for row in cur.fetchall()}

    # Real data needed for the task (ARS)
    fv_rows = [
        # security_id, fiscal_year, fair_value_millions
        (name_to_id["Auction-Rate Securities"], 2008, 192.0),
        (name_to_id["Auction-Rate Securities"], 2009, 180.0),
        (name_to_id["Auction-Rate Securities"], 2010, 106.0),
    ]

    # Distractor data – other securities / years
    import random

    def rand(min_v: float, max_v: float) -> float:
        return round(random.uniform(min_v, max_v), 2)

    for sec_name in (
        "Corporate Bonds",
        "Municipal Bonds",
        "Mortgage-Backed Securities",
        "Tech Growth ETF",
        "Healthcare Value Fund",
    ):
        sid = name_to_id[sec_name]
        for year in (2008, 2009, 2010):
            fv_rows.append((sid, year, rand(50, 500)))

    _exec_many(
        cur,
        "INSERT INTO fair_value_yearly (security_id, fiscal_year, fair_value_millions) VALUES (?, ?, ?);",
        fv_rows,
    )


def _populate_attributes(cur: sqlite3.Cursor):
    cur.execute("SELECT id, security_name FROM securities;")
    rows = cur.fetchall()

    attributes = []
    for sid, name in rows:
        if "Securities" in name:
            rating = "AA" if name == "Auction-Rate Securities" else "A"
            attributes.append((sid, "average_credit_rating", rating))
        else:
            attributes.append((sid, "expense_ratio", f"{round(0.05 + sid * 0.01, 2):.2%}"))

    _exec_many(
        cur,
        "INSERT INTO security_attributes (security_id, attribute, value) VALUES (?, ?, ?);",
        attributes,
    )


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Destination path for the generated database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    conn = _create_connection(args.output)
    try:
        _initialise_schema(conn)
        cur = conn.cursor()
        _populate_securities(cur)
        _populate_fair_values(cur)
        _populate_attributes(cur)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    main()
