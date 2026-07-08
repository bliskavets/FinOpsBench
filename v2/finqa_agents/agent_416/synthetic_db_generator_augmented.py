import argparse
import random
import sqlite3
from datetime import date
from pathlib import Path

"""
synthetic_db_generator_augmented.py (FIXED)
-----------------------------------------
This *augmented* DB generator was failing because a **previous** (simpler)
version of the database that already existed on disk defined the table
`debt_maturities` with only **two** columns:
    year_label TEXT PRIMARY KEY,
    amount_thousands INTEGER

When we attempted to INSERT three-column rows (year_label, category_id,
amount_thousands) SQLite raised:
    OperationalError: table debt_maturities has 2 columns but 3 values were supplied

The fix is straightforward:  before we (re-)create the schema we *always*
drop any tables that may already exist.  That guarantees the schema we
create matches the INSERT statements that follow and keeps the DB file
name (`synthetic_finance.db`) unchanged – other modules continue to work
without modifications.
"""

###############################################################################
# Utility helpers                                                              #
###############################################################################

def _drop_existing_tables(conn: sqlite3.Connection) -> None:
    """Remove all tables we are about to (re)create so that the schema is fresh."""
    cur = conn.cursor()
    cur.executescript(
        """
        DROP TABLE IF EXISTS hedging_contracts;
        DROP TABLE IF EXISTS payments_schedule;
        DROP TABLE IF EXISTS instruments;
        DROP TABLE IF EXISTS debt_maturities;
        DROP TABLE IF EXISTS maturity_categories;
        DROP TABLE IF EXISTS calendars;
        """
    )
    conn.commit()


def _create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # 1) calendars ---------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE calendars (
            year_label  TEXT PRIMARY KEY,
            seq_index   INTEGER NOT NULL,
            start_date  TEXT NOT NULL
        );
        """
    )

    # 2) maturity_categories ----------------------------------------------
    cur.execute(
        """
        CREATE TABLE maturity_categories (
            category_id   INTEGER PRIMARY KEY,
            category_name TEXT NOT NULL UNIQUE
        );
        """
    )

    # 3) debt_maturities ---------------------------------------------------
    cur.execute(
        """
        CREATE TABLE debt_maturities (
            year_label       TEXT NOT NULL,
            category_id      INTEGER NOT NULL,
            amount_thousands INTEGER NOT NULL,
            PRIMARY KEY (year_label, category_id),
            FOREIGN KEY (year_label)  REFERENCES calendars(year_label),
            FOREIGN KEY (category_id) REFERENCES maturity_categories(category_id)
        );
        """
    )

    # 4) noise tables ------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE instruments (
            instrument_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            instrument_name TEXT,
            interest_rate   REAL
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE payments_schedule (
            payment_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            instrument_id     INTEGER,
            due_date          TEXT,
            amount_thousands  INTEGER,
            FOREIGN KEY (instrument_id) REFERENCES instruments(instrument_id)
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE hedging_contracts (
            contract_id INTEGER PRIMARY KEY AUTOINCREMENT,
            counterparty TEXT,
            notional     INTEGER,
            maturity     TEXT
        );
        """
    )

    conn.commit()

###############################################################################
# Data population                                                             #
###############################################################################

def _populate_reference_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # calendars ------------------------------------------------------------
    calendars_rows = [
        ("2008", 1, "2008-01-01"),
        ("2009", 2, "2009-01-01"),
        ("2010", 3, "2010-01-01"),
        ("2011", 4, "2011-01-01"),
        ("2012", 5, "2012-01-01"),
        ("thereafter", 6, "2013-01-01"),  # placeholder start_date
    ]
    cur.executemany("INSERT INTO calendars VALUES (?,?,?);", calendars_rows)

    # maturity_categories --------------------------------------------------
    categories = [(1, "scheduled"), (2, "aggregate")]
    cur.executemany("INSERT INTO maturity_categories VALUES (?,?);", categories)

    # debt_maturities ------------------------------------------------------
    scheduled_rows = [
        ("2008", 1, 1817),
        ("2009", 1, 1241),
        ("2010", 1, 78828),
        ("2011", 1, 13714),
        ("2012", 1, 1894998),
    ]
    aggregate_rows = [
        ("thereafter", 2, 2292895),
        ("total cash obligations", 2, 4283493),
        ("accreted value discount/premium", 2, 1791),
        ("balance as of 2007-12-31", 2, 4285284),
    ]
    cur.executemany("INSERT INTO debt_maturities VALUES (?,?,?);", scheduled_rows)
    cur.executemany("INSERT INTO debt_maturities VALUES (?,?,?);", aggregate_rows)

    conn.commit()


def _populate_noise_data(conn: sqlite3.Connection, seed: int = 123) -> None:
    random.seed(seed)
    cur = conn.cursor()

    # 1) instruments -------------------------------------------------------
    names = [
        "Senior Notes 5.00% 2025",
        "Revolving Credit Facility",
        "Term Loan B",
        "Subordinated Notes 2030",
    ]
    for nm in names:
        cur.execute(
            "INSERT INTO instruments (instrument_name, interest_rate) VALUES (?,?);",
            (nm, round(random.uniform(2.0, 8.0), 2)),
        )

    # 2) payments_schedule -------------------------------------------------
    instr_ids = [row[0] for row in cur.execute("SELECT instrument_id FROM instruments;").fetchall()]
    for iid in instr_ids:
        for yr in range(2008, 2015):
            due_dt = date(yr, random.randint(1, 12), random.randint(1, 28)).isoformat()
            cur.execute(
                "INSERT INTO payments_schedule (instrument_id, due_date, amount_thousands) VALUES (?,?,?);",
                (iid, due_dt, random.randint(500, 5000)),
            )

    # 3) hedging_contracts --------------------------------------------------
    for _ in range(10):
        cur.execute(
            "INSERT INTO hedging_contracts (counterparty, notional, maturity) VALUES (?,?,?);",
            (
                random.choice(["Bank A", "Bank B", "Bank C", "Broker D"]),
                random.randint(10000, 50000),
                date(random.randint(2014, 2025), random.randint(1, 12), 1).isoformat(),
            ),
        )

    conn.commit()

###############################################################################
# Main                                                                        #
###############################################################################

def main(db_path: str) -> None:
    # Ensure parent directory exists --------------------------------------
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        _drop_existing_tables(conn)
        _create_schema(conn)
        _populate_reference_data(conn)
        _populate_noise_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate the *augmented* synthetic finance database with distraction tables.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    main(args.output)
