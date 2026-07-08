import argparse
import random
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic Database Generator – AUGMENTED VERSION
# -----------------------------------------------------------------------------
# This generator builds a significantly richer SQLite database intended to
# increase the solution path length for the agent.  In particular, the single
# table from the basic environment has been decomposed into several related
# tables and populated with extra (distractor) data that are NOT required to
# answer the target question.
#
# Schema (overview)
# -----------------
# 1. calendar_year
#       id        INTEGER  PRIMARY KEY
#       year      INTEGER  UNIQUE
#
# 2. txn_type_lookup
#       code      TEXT     PRIMARY KEY   -- e.g. "INIT", "INC", "DEC", "FINAL"
#       full_name TEXT                   -- Human-readable description
#
# 3. valuation_transaction
#       id            INTEGER PRIMARY KEY AUTOINCREMENT
#       year_id       INTEGER  NOT NULL   -- FK → calendar_year(id)
#       txn_type      TEXT     NOT NULL   -- FK → txn_type_lookup(code)
#       amount        INTEGER  NOT NULL   -- Signed magnitude in USD thousands
#
# 4. other_financial_metric   <–– purely distractor noise
#       id            INTEGER PRIMARY KEY
#       year_id       INTEGER NOT NULL        -- FK → calendar_year(id)
#       metric_name   TEXT    NOT NULL
#       metric_value  REAL    NOT NULL
#
# Key design decision:  The end-of-year valuation-allowance balance is now
# stored explicitly as a row with txn_type = "FINAL" in valuation_transaction.
# An agent can either fetch that specific row OR (more challengingly) derive
# it by summing INIT + INC + DEC for the given year.  Both paths are valid.
# -----------------------------------------------------------------------------

VALID_YEARS = list(range(2008, 2016))  # 2008-2015 inclusive for extra noise

# Ground-truth balances pulled from the scenario description
GROUND_TRUTH = {
    2010: {
        "INIT": 25621,
        "INC": 907,
        "DEC": -2740,
        "FINAL": 23788,
    },
    2011: {
        "INIT": 23788,
        "INC": 1525,
        "DEC": -3734,
        "FINAL": 21579,
    },
    2012: {
        "INIT": 21579,
        "INC": 0,
        "DEC": -2059,
        "FINAL": 19520,
    },
}

# Transaction-type dictionary
TXN_TYPES = {
    "INIT": "Opening balance at January 1",
    "INC": "Increases in current period tax positions",
    "DEC": "Decreases in current period tax positions",
    "FINAL": "Balance at December 31 (closing balance)",
}


def create_connection(db_path: str) -> sqlite3.Connection:
    """Create (or overwrite) the SQLite database located at *db_path*."""
    # Ensure parent directory exists
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    # Enforce foreign-key constraints
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_schema(conn: sqlite3.Connection):
    """Create the full augmented schema."""
    cur = conn.cursor()
    # Drop any pre-existing objects so the script is idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS other_financial_metric;
        DROP TABLE IF EXISTS valuation_transaction;
        DROP TABLE IF EXISTS txn_type_lookup;
        DROP TABLE IF EXISTS calendar_year;
        """
    )

    cur.execute(
        """
        CREATE TABLE calendar_year (
            id   INTEGER PRIMARY KEY,
            year INTEGER NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE txn_type_lookup (
            code      TEXT PRIMARY KEY,
            full_name TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE valuation_transaction (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id   INTEGER NOT NULL,
            txn_type  TEXT    NOT NULL,
            amount    INTEGER NOT NULL,
            FOREIGN KEY (year_id)  REFERENCES calendar_year(id) ON DELETE CASCADE,
            FOREIGN KEY (txn_type) REFERENCES txn_type_lookup(code) ON DELETE CASCADE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE other_financial_metric (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id      INTEGER NOT NULL,
            metric_name  TEXT    NOT NULL,
            metric_value REAL    NOT NULL,
            FOREIGN KEY(year_id) REFERENCES calendar_year(id) ON DELETE CASCADE
        );
        """
    )

    conn.commit()


def populate_lookup_tables(conn: sqlite3.Connection):
    """Insert static lookup data (TXN_TYPES)."""
    conn.executemany(
        "INSERT INTO txn_type_lookup (code, full_name) VALUES (?, ?)",
        list(TXN_TYPES.items()),
    )
    conn.commit()


def populate_calendar_years(conn: sqlite3.Connection):
    """Populate the calendar_year table for the VALID_YEARS set."""
    conn.executemany(
        "INSERT INTO calendar_year (year) VALUES (?)",
        [(y,) for y in VALID_YEARS],
    )
    conn.commit()


def fetch_year_id(conn: sqlite3.Connection, year: int) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM calendar_year WHERE year = ?", (year,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Year {year} not present in calendar_year table.")
    return row[0]


def populate_valuation_transactions(conn: sqlite3.Connection):
    """Insert valuation-allowance transactions for all years.

    For years where we do not have ground-truth numbers, generate random-looking
    synthetic values that are *inconsistent* with the actual scenario to act as
    distractors.
    """
    cur = conn.cursor()

    for yr in VALID_YEARS:
        yid = fetch_year_id(conn, yr)

        if yr in GROUND_TRUTH:
            txn_map = GROUND_TRUTH[yr]
        else:
            # Fabricate noisy data
            init = random.randint(15000, 40000)
            inc = random.randint(0, 4000)
            dec = -random.randint(0, 5000)
            final = init + inc + dec
            txn_map = {"INIT": init, "INC": inc, "DEC": dec, "FINAL": final}

        # Insert four rows per year (one per txn_type)
        rows = [(yid, code, amt) for code, amt in txn_map.items()]
        cur.executemany(
            "INSERT INTO valuation_transaction (year_id, txn_type, amount) VALUES (?,?,?)",
            rows,
        )

    conn.commit()


def populate_other_metrics(conn: sqlite3.Connection):
    """Populate the other_financial_metric table with additional noise."""
    METRIC_NAMES = [
        "total_assets",
        "operating_income",
        "free_cash_flow",
        "debt_to_equity",
    ]
    cur = conn.cursor()

    for yr in VALID_YEARS:
        yid = fetch_year_id(conn, yr)
        for m in METRIC_NAMES:
            value = random.uniform(100.0, 10000.0)
            cur.execute(
                "INSERT INTO other_financial_metric (year_id, metric_name, metric_value) VALUES (?,?,?)",
                (yid, m, value),
            )
    conn.commit()


def build_database(db_path: str):
    conn = create_connection(db_path)
    try:
        init_schema(conn)
        populate_lookup_tables(conn)
        populate_calendar_years(conn)
        populate_valuation_transactions(conn)
        populate_other_metrics(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB with a more complex schema."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
