import argparse
import os
import sqlite3
from datetime import date


def create_connection(db_path: str):
    """Create (or recreate) the SQLite file and return a live connection."""
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


# ---------------------------------------------------------------------------
# Schema definition
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Table that lists reporting years so that other tables can reference them
    cur.execute(
        """
        CREATE TABLE reporting_year (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            yr      INTEGER NOT NULL UNIQUE,
            comment TEXT
        );
        """
    )

    # Point-in-time balances (e.g. year-end # of cases)
    cur.execute(
        """
        CREATE TABLE balance_snapshot (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            reporting_year_id INTEGER NOT NULL,
            snapshot_date    TEXT    NOT NULL,  -- ISO date string
            case_count       INTEGER NOT NULL,
            FOREIGN KEY (reporting_year_id) REFERENCES reporting_year(id)
        );
        """
    )

    # Movements that occurred during the fiscal year (signed quantities)
    cur.execute(
        """
        CREATE TABLE case_movement (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            reporting_year_id INTEGER NOT NULL,
            movement_code    TEXT    NOT NULL,  -- e.g. ADJ, NEW, RSV
            movement_label   TEXT    NOT NULL,  -- Human description
            quantity         INTEGER NOT NULL,  -- Signed integer
            FOREIGN KEY (reporting_year_id) REFERENCES reporting_year(id)
        );
        """
    )

    # An unrelated table that is *noise* for the agent
    cur.execute(
        """
        CREATE TABLE lawsuit_registry (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            jurisdiction  TEXT,
            plaintiff     TEXT,
            filing_date   TEXT,
            status        TEXT
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Synthetic data population helpers
# ---------------------------------------------------------------------------


def add_reporting_years(conn: sqlite3.Connection):
    cur = conn.cursor()
    years = [
        (2008, "Pre-period reference year"),
        (2009, "Beginning balance year for question"),
        (2010, "Target year for question"),
        (2011, "Post-period reference year"),
    ]
    cur.executemany("INSERT INTO reporting_year (yr, comment) VALUES (?, ?);", years)
    conn.commit()


def rid(conn: sqlite3.Connection, year: int) -> int:
    """Return reporting_year.id for a given calendar year."""
    cur = conn.execute("SELECT id FROM reporting_year WHERE yr = ?;", (year,))
    return cur.fetchone()[0]


def add_balance_snapshots(conn: sqlite3.Connection):
    rows = [
        # year, snapshot_date, case_count
        (2008, date(2008, 12, 31).isoformat(), 500),
        (2009, date(2009, 12, 31).isoformat(), 526),
        (2010, date(2010, 12, 31).isoformat(), 499),
        (2011, date(2011, 12, 31).isoformat(), 480),  # irrelevant
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO balance_snapshot (reporting_year_id, snapshot_date, case_count) VALUES (?,?,?);",
        [(rid(conn, y), d, c) for (y, d, c) in rows],
    )
    conn.commit()


def add_case_movements(conn: sqlite3.Connection):
    # Define movements for multiple years, but only 2010 is relevant.
    movements = [
        # (year, code, label, qty)
        (2009, "ADJ", "Case adjustments", 1),
        (2009, "NEW", "New cases filed", 35),
        (2009, "RSV", "Resolved cases", -10),
        # -----------------------------------------------------------
        (2010, "ADJ", "Case adjustments", 2),
        (2010, "NEW", "New cases filed", 41),
        (2010, "RSV", "Resolved cases", -70),
        # -----------------------------------------------------------
        (2011, "ADJ", "Case adjustments", -3),
        (2011, "NEW", "New cases filed", 20),
        (2011, "RSV", "Resolved cases", -16),
    ]
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO case_movement (reporting_year_id, movement_code, movement_label, quantity)
        VALUES (?,?,?,?);
        """,
        [(rid(conn, y), code, label, qty) for (y, code, label, qty) in movements],
    )
    conn.commit()


def add_noise_lawsuits(conn: sqlite3.Connection):
    rows = [
        ("California", "John Doe", "2009-03-01", "closed"),
        ("Texas", "ACME Corp", "2010-07-15", "pending"),
        ("New York", "Jane Smith", "2011-11-30", "dismissed"),
    ]
    conn.executemany(
        "INSERT INTO lawsuit_registry (jurisdiction, plaintiff, filing_date, status) VALUES (?,?,?,?);",
        rows,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB for asbestos case task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written.",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        add_reporting_years(conn)
        add_balance_snapshots(conn)
        add_case_movements(conn)
        add_noise_lawsuits(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
