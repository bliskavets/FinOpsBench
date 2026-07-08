import argparse
import sqlite3
from pathlib import Path
from random import randint, uniform, choice

"""
Augmented synthetic database generator
-------------------------------------
This version creates a richer schema than the minimal generator:

1.   award_types         – catalogue of equity award programmes.
2.   report_dates         – catalogue of reporting/measurement dates.
3.   expense_entries      – amounts of compensation expense (recognised / un-recognised).
4.   share_positions      – number of shares outstanding per award on each date with a
                             unit column ("units", "thousand", "million").  Multiple rows
                             for different units can coexist to introduce potential traps.

The data necessary to answer the target question (performance-retention awards on
2009-12-31) are inserted, together with a large amount of irrelevant but plausible
noise meant to make the environment harder for an agentic model to navigate.
"""

DB_DEFAULT_NAME = "synthetic_finance.db"

# --------------------------------------------------------------------------------------
# SCHEMA HELPERS
# --------------------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS award_types (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT UNIQUE NOT NULL,
            description   TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS report_dates (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            date_iso    TEXT UNIQUE NOT NULL  -- YYYY-MM-DD
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS expense_entries (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            award_type_id     INTEGER NOT NULL,
            report_date_id    INTEGER NOT NULL,
            expense_type      TEXT NOT NULL,                 -- e.g. 'recognised', 'unrecognised'
            amount_usd        REAL NOT NULL,                 -- stored in plain USD
            FOREIGN KEY (award_type_id)  REFERENCES award_types(id),
            FOREIGN KEY (report_date_id) REFERENCES report_dates(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS share_positions (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            award_type_id     INTEGER NOT NULL,
            report_date_id    INTEGER NOT NULL,
            shares            REAL NOT NULL,
            unit              TEXT NOT NULL,                 -- 'units', 'thousand', 'million'
            FOREIGN KEY (award_type_id)  REFERENCES award_types(id),
            FOREIGN KEY (report_date_id) REFERENCES report_dates(id)
        );
        """
    )

    conn.commit()

# --------------------------------------------------------------------------------------
# SEEDING HELPERS
# --------------------------------------------------------------------------------------


def _upsert(cur, table: str, unique_col: str, value: str) -> int:
    """Insert a value into a 1-column lookup table if not present and return its id."""
    cur.execute(f"SELECT id FROM {table} WHERE {unique_col} = ?", (value,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute(f"INSERT INTO {table} ({unique_col}) VALUES (?)", (value,))
    return cur.lastrowid


def insert_core_data(conn: sqlite3.Connection):
    """Insert the rows strictly required to answer the target question."""
    cur = conn.cursor()

    # Ensure clean state
    for tbl in ("expense_entries", "share_positions", "award_types", "report_dates"):
        cur.execute(f"DELETE FROM {tbl};")

    # 1. Insert look-up data for award and date
    perf_retention_id  = _upsert(cur, "award_types",  "name", "performance_retention")
    stock_opt_id       = _upsert(cur, "award_types",  "name", "stock_options")        # noise

    dt_2009            = _upsert(cur, "report_dates", "date_iso", "2009-12-31")
    dt_2008            = _upsert(cur, "report_dates", "date_iso", "2008-12-31")         # noise
    dt_2010            = _upsert(cur, "report_dates", "date_iso", "2010-12-31")         # noise

    # 2. Insert the *true* expense entry (22 000 000 USD un-recognised)
    cur.execute(
        """
        INSERT INTO expense_entries (award_type_id, report_date_id, expense_type, amount_usd)
        VALUES (?,?,?,?);
        """,
        (perf_retention_id, dt_2009, "unrecognised", 22_000_000.0),
    )

    # 3. Insert the *true* share position (1 060 thousand).
    cur.execute(
        """
        INSERT INTO share_positions (award_type_id, report_date_id, shares, unit)
        VALUES (?,?,?,?);
        """,
        (perf_retention_id, dt_2009, 1060.0, "thousand"),
    )

    # Also insert the same figure expressed in millions to increase ambiguity
    cur.execute(
        """
        INSERT INTO share_positions (award_type_id, report_date_id, shares, unit)
        VALUES (?,?,?,?);
        """,
        (perf_retention_id, dt_2009, 1.06, "million"),
    )

    # ----------------------------------------------------------------------------------
    # NOISE  ─ Insert lots of irrelevant data to make the DB harder to navigate
    # ----------------------------------------------------------------------------------

    # Random helper to create plausible-looking numbers
    def rnd(mn, mx):
        return round(uniform(mn, mx), 2)

    expense_types = ["recognised", "unrecognised", "accelerated", "deferred"]
    units         = ["units", "thousand", "million"]

    # Insert random data for other award types / dates
    for _ in range(100):  # reasonably large amount of noise
        award_id    = choice([perf_retention_id, stock_opt_id])
        date_id     = choice([dt_2008, dt_2009, dt_2010])
        exptype     = choice(expense_types)
        amt         = rnd(500_000, 50_000_000)  # between 0.5m and 50m
        cur.execute(
            """
            INSERT INTO expense_entries (award_type_id, report_date_id, expense_type, amount_usd)
            VALUES (?,?,?,?);
            """,
            (award_id, date_id, exptype, amt),
        )

    # Insert lots of random share positions in different units for confusion
    for _ in range(200):
        award_id = choice([perf_retention_id, stock_opt_id])
        date_id  = choice([dt_2008, dt_2009, dt_2010])
        unit     = choice(units)
        if unit == "units":
            shares = randint(10_000, 2_000_000)
        elif unit == "thousand":
            shares = rnd(10, 3_000)
        else:  # million
            shares = rnd(0.01, 4)
        cur.execute(
            """
            INSERT INTO share_positions (award_type_id, report_date_id, shares, unit)
            VALUES (?,?,?,?);
            """,
            (award_id, date_id, shares, unit),
        )

    conn.commit()

# --------------------------------------------------------------------------------------
# MAIN
# --------------------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database for the environment."
    )
    parser.add_argument(
        "--output",
        type=str,
        default=DB_DEFAULT_NAME,
        help="Path where the SQLite DB will be stored",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # always start fresh so the generator is idempotent

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        insert_core_data(conn)

    print(f"Augmented synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
