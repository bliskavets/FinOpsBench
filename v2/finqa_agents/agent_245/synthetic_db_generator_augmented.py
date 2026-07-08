import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _connect(db_path: Path) -> sqlite3.Connection:
    """Create a SQLite connection (enforces foreign keys)."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


# ---------------------------------------------------------------------------
# Schema creation
# ---------------------------------------------------------------------------

def _create_schema(conn: sqlite3.Connection) -> None:
    """Create a richer schema than in the basic version to add complexity."""

    # Table holding distinct calendar periods (could be of arbitrary length)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS calendar_periods (
            id           INTEGER PRIMARY KEY,
            start_date   DATE    NOT NULL,
            end_date     DATE    NOT NULL,
            fiscal_year  INTEGER NOT NULL
        );
        """
    )

    # Table describing every authorised repurchase / equity-related programme
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS purchase_programs (
            id                  INTEGER PRIMARY KEY,
            name                TEXT    NOT NULL,
            publicly_announced  INTEGER NOT NULL     -- 1 = yes, 0 = no
        );
        """
    )

    # Fact table: concrete purchases executed within a period under a program
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS purchases (
            id            INTEGER PRIMARY KEY,
            period_id     INTEGER NOT NULL,
            program_id    INTEGER NOT NULL,
            shares        INTEGER NOT NULL,
            price_per_sh  REAL,
            FOREIGN KEY (period_id)  REFERENCES calendar_periods(id),
            FOREIGN KEY (program_id) REFERENCES purchase_programs(id)
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Data seeding helpers
# ---------------------------------------------------------------------------

PERIOD_ROWS: List[Tuple[int, str, str, int]] = [
    # Only three periods are really relevant for the 2006-Q4 computation, but
    # we add more rows (noise) so that an agent must stay on the right path.
    (1, "2006-10-01", "2006-10-28", 2006),
    (2, "2006-10-29", "2006-11-25", 2006),
    (3, "2006-11-26", "2006-12-31", 2006),
    # Irrelevant extra periods (noise)
    (4, "2006-09-03", "2006-09-30", 2006),   # earlier 2006 period – only non-public purchases
    (5, "2007-01-01", "2007-01-27", 2007),   # next-year period
]

PROGRAM_ROWS: List[Tuple[int, str, int]] = [
    (1, "2006 Stock Repurchase Program", 1),  # Publicly announced (main one)
    (2, "Employee Tax Withholding Transactions", 0),
    (3, "2005 Stock Repurchase Program", 1),  # Public programme but finished earlier
    (4, "Private Treasury Optimisation", 0),
]

PURCHASE_ROWS: List[Tuple[int, int, int, int, float]] = [
    #  ---------- 2006-Q4 data (true signal) ----------
    # 10/1/06-10/28/06 – only employee transactions (non-public)
    (1, 1, 2, 5284, 25.82),

    # 10/29/06-11/25/06 – public + misc
    (2, 2, 1, 15_613_158, 22.39),  # public – part of denominator (and < cutoff)
    (3, 2, 2, 8445, 22.00),        # non-public noise

    # 11/26/06-12/31/06 – public + misc
    (4, 3, 1, 16_425_602, 21.29),  # public – after cutoff   (numerator)
    (5, 3, 2, 1267, 21.00),        # non-public noise

    # ---------- Noise rows (should be ignored for the question) ----------
    # Earlier 2006 period – only non-public
    (6, 4, 4, 100_000, 19.50),

    # 2007 period – mixture of public / non-public
    (7, 5, 1, 5_000_000, 20.00),   # public but outside 2006
    (8, 5, 2, 10_000, 20.10),
]


def _seed_data(conn: sqlite3.Connection) -> None:
    """Populate the database with the rows defined above."""

    conn.executemany(
        "INSERT INTO calendar_periods (id, start_date, end_date, fiscal_year) VALUES (?, ?, ?, ?);",
        PERIOD_ROWS,
    )

    conn.executemany(
        "INSERT INTO purchase_programs (id, name, publicly_announced) VALUES (?, ?, ?);",
        PROGRAM_ROWS,
    )

    conn.executemany(
        "INSERT INTO purchases (id, period_id, program_id, shares, price_per_sh) VALUES (?, ?, ?, ?, ?);",
        PURCHASE_ROWS,
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the SQLite DB should be written (will be overwritten if exists).",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh each time

    with _connect(db_path) as conn:
        _create_schema(conn)
        _seed_data(conn)


if __name__ == "__main__":
    main()
