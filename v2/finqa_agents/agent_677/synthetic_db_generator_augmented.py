import argparse
import sqlite3
from datetime import date

"""
synthetic_db_generator_augmented.py
===================================

A **fixed** and more elaborate version of the synthetic finance database.
The previous revision crashed when it was executed *after* the simple
`synthetic_db_generator.py` because the original DB already contained a table
called `dividends` with a different schema (and NOT-NULL columns that were not
populated by the augmented script).

Solution: explicitly drop the old tables – if they exist – before creating the
new augmented schema.  This makes the script idempotent and guarantees that the
schema matches the `INSERT` statements below, regardless of whether an older
version of the database file is still present on disk.

Schema overview (unchanged)
---------------------------
1. dividends
   -------------
   id                INTEGER  PK
   declaration_date  DATE
   record_date       DATE
   payment_date      DATE

2. dividend_components
   --------------------
   id                     INTEGER  PK
   dividend_id            INTEGER  FK -> dividends(id)
   component_type         TEXT         – e.g. "regular", "special", "preferred"
   currency               TEXT         – ISO currency code (e.g., "USD")
   per_share_cents        INTEGER      – Cash per share expressed **in cents**
   aggregate_usd_millions REAL         – Aggregate cash out-flow in millions USD

Only the *regular* USD component for the dividend whose **record date is
2015-12-30** is needed to answer the task question.  All other rows are added
solely as decoys.
"""

# ---------------------------------------------------------------------------
#   Helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    """(Re)create the augmented schema in *conn*.

    We first drop any tables that might have been created by the *simple*
    database generator.  This prevents NOT-NULL constraint errors that arise
    when the old schema is still present.
    """
    conn.executescript(
        """
        PRAGMA foreign_keys = OFF;  -- Temporarily disable to allow dropping

        DROP TABLE IF EXISTS dividend_components;
        DROP TABLE IF EXISTS dividends;

        PRAGMA foreign_keys = ON;

        CREATE TABLE dividends (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            declaration_date DATE    NOT NULL,
            record_date      DATE    NOT NULL,
            payment_date     DATE    NOT NULL
        );

        CREATE TABLE dividend_components (
            id                     INTEGER PRIMARY KEY AUTOINCREMENT,
            dividend_id            INTEGER NOT NULL REFERENCES dividends(id),
            component_type         TEXT    NOT NULL,   -- "regular", "special", etc.
            currency               TEXT    NOT NULL,   -- ISO code, e.g. "USD"
            per_share_cents        INTEGER NOT NULL,   -- stored in *cents*
            aggregate_usd_millions REAL    NOT NULL    -- USD millions irrespective of *currency*
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection) -> None:
    """Populate the database with both relevant and noise rows."""

    # ------------------------------------------------------------------
    # 1️⃣  Insert parent rows into *dividends*
    # ------------------------------------------------------------------
    dividend_rows = [
        # (declaration_date, record_date, payment_date)
        (date(2014, 10, 30), date(2014, 12, 30), date(2015, 1, 30)),   # id 1 – noise
        (date(2015, 10, 29), date(2015, 12, 30), date(2016, 1, 29)),   # id 2 – TARGET
        (date(2016, 4, 28),  date(2016, 6, 30),  date(2016, 7, 29)),   # id 3 – noise
        (date(2015, 9, 15),  date(2015, 11, 15), date(2015, 12, 15)),  # id 4 – noise (EUR)
    ]

    conn.executemany(
        """
        INSERT INTO dividends (
            declaration_date,
            record_date,
            payment_date
        )
        VALUES (?, ?, ?)
        """,
        dividend_rows,
    )

    # Map *record_date* → *dividend_id* for later convenience
    cursor = conn.execute("SELECT id, record_date FROM dividends")
    dividend_ids = {row[1]: row[0] for row in cursor.fetchall()}

    # ------------------------------------------------------------------
    # 2️⃣  Insert rows into *dividend_components*
    # ------------------------------------------------------------------
    component_rows = [
        # (dividend_id, component_type, currency, per_share_cents, aggregate_usd_millions)
        # Historic noise -------------------------------------------------
        (dividend_ids[date(2014, 12, 30)], "regular",  "USD", 27, 40.0),

        # TARGET dividend (record date 2015-12-30) -----------------------
        (dividend_ids[date(2015, 12, 30)], "regular",  "USD", 29, 43.0),  # needed
        (dividend_ids[date(2015, 12, 30)], "special",  "USD",  5,  7.4),  # decoy

        # Future dividend (noise) ---------------------------------------
        (dividend_ids[date(2016, 6, 30)],  "regular",  "USD", 30, 44.5),

        # Foreign-currency dividend (noise) -----------------------------
        (dividend_ids[date(2015, 11, 15)], "regular",  "EUR", 25, 30.0),
    ]

    conn.executemany(
        """
        INSERT INTO dividend_components (
            dividend_id,
            component_type,
            currency,
            per_share_cents,
            aggregate_usd_millions
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        component_rows,
    )

    conn.commit()

# ---------------------------------------------------------------------------
#   Entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Create the augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (will be overwritten if it already exists)",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
        print(f"Augmented synthetic database created at {args.output} ✅")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
