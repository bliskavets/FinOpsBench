import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

###############################################################################
# Utility helpers
###############################################################################

def _connect(db_path: str) -> sqlite3.Connection:
    """Open a SQLite connection with FK support."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _drop_old_tables(cur: sqlite3.Cursor) -> None:
    """Remove any tables that may exist from an earlier *non-augmented* schema.

    If the project was previously executed, a simpler `benefit_payments` table
    (with different columns) may already be present.  We drop every table that
    we intend to recreate so the *augmented* schema is applied cleanly.
    """
    tables_to_drop = [
        "yearly_benefit_breakdown",
        "benefit_payments",
        "asset_allocations",
        "periods",
        "regions",
    ]
    for tbl in tables_to_drop:
        cur.execute(f"DROP TABLE IF EXISTS {tbl};")


def _create_tables(cur: sqlite3.Cursor) -> None:
    """Create all tables for the *augmented* schema."""

    # ---- regions ---------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE regions (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL,   -- e.g. 'u.s.'
            region_code  TEXT UNIQUE NOT NULL    -- e.g. 'US'
        );
        """
    )

    # ---- periods ---------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE periods (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            label      TEXT UNIQUE NOT NULL,      -- '2024-2028', '2019', ...
            start_year INTEGER NOT NULL,
            end_year   INTEGER NOT NULL
        );
        """
    )

    # ---- benefit_payments -----------------------------------------------
    cur.execute(
        """
        CREATE TABLE benefit_payments (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            region_id    INTEGER NOT NULL REFERENCES regions(id),
            period_id    INTEGER NOT NULL REFERENCES periods(id),
            total_amount REAL    NOT NULL
        );
        """
    )

    # ---- yearly_benefit_breakdown (noise table) --------------------------
    cur.execute(
        """
        CREATE TABLE yearly_benefit_breakdown (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            benefit_payment_id INTEGER NOT NULL REFERENCES benefit_payments(id),
            year               INTEGER NOT NULL,
            amount             REAL    NOT NULL
        );
        """
    )

    # ---- asset_allocations (irrelevant noise) ---------------------------
    cur.execute(
        """
        CREATE TABLE asset_allocations (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            region_id   INTEGER NOT NULL REFERENCES regions(id),
            asset_type  TEXT    NOT NULL,
            allocation_pct REAL NOT NULL
        );
        """
    )


def _insert_many(cur: sqlite3.Cursor, sql: str, rows: List[Tuple]):
    cur.executemany(sql, rows)


def _populate_tables(cur: sqlite3.Cursor):
    # ------------------------ regions ------------------------------------
    regions = [
        ("u.s.", "US"),
        ("international", "INTL"),
        ("canada", "CA"),  # distractor
    ]
    _insert_many(cur, "INSERT INTO regions (name, region_code) VALUES (?, ?);", regions)

    # ------------------------ periods ------------------------------------
    periods = [
        ("2019", 2019, 2019),
        ("2020", 2020, 2020),
        ("2021", 2021, 2021),
        ("2022", 2022, 2022),
        ("2023", 2023, 2023),
        ("2024-2028", 2024, 2028),
    ]
    _insert_many(cur, "INSERT INTO periods (label, start_year, end_year) VALUES (?, ?, ?);", periods)

    # Helpers to fetch FK ids ------------------------------------------------
    def region_id(name: str) -> int:
        (rid,) = cur.execute("SELECT id FROM regions WHERE name = ?;", (name,)).fetchone()
        return rid

    def period_id(label: str) -> int:
        (pid,) = cur.execute("SELECT id FROM periods WHERE label = ?;", (label,)).fetchone()
        return pid

    # ------------------- benefit_payments (totals) -------------------------
    payment_rows = [
        (region_id("u.s."), period_id("2019"), 165.5),
        (region_id("u.s."), period_id("2020"), 152.4),
        (region_id("u.s."), period_id("2021"), 157.0),
        (region_id("u.s."), period_id("2022"), 163.7),
        (region_id("u.s."), period_id("2023"), 167.9),
        (region_id("u.s."), period_id("2024-2028"), 900.2),
        # International rows
        (region_id("international"), period_id("2019"), 52.8),
        (region_id("international"), period_id("2020"), 53.9),
        (region_id("international"), period_id("2021"), 55.6),
        (region_id("international"), period_id("2022"), 56.0),
        (region_id("international"), period_id("2023"), 60.6),
        (region_id("international"), period_id("2024-2028"), 336.8),
        # Distractor entry
        (region_id("canada"), period_id("2024-2028"), 101.1),
    ]
    _insert_many(cur, "INSERT INTO benefit_payments (region_id, period_id, total_amount) VALUES (?, ?, ?);", payment_rows)

    # ---------------- yearly_benefit_breakdown (noise) --------------------
    (bp_id_us_2428,) = cur.execute(
        "SELECT id FROM benefit_payments bp JOIN regions r ON bp.region_id = r.id JOIN periods p ON bp.period_id = p.id WHERE r.name = 'u.s.' AND p.label = '2024-2028';"
    ).fetchone()

    yearly_amount = 900.2 / 5
    breakdown_rows = [(bp_id_us_2428, yr, yearly_amount) for yr in range(2024, 2029)]
    _insert_many(cur, "INSERT INTO yearly_benefit_breakdown (benefit_payment_id, year, amount) VALUES (?, ?, ?);", breakdown_rows)

    # ------------------------- asset_allocations --------------------------
    allocation_rows = [
        (region_id("u.s."), "Equity", 55.0),
        (region_id("u.s."), "Fixed Income", 40.0),
        (region_id("u.s."), "Real Estate", 5.0),
        (region_id("international"), "Equity", 60.0),
        (region_id("canada"), "Bonds", 70.0),
    ]
    _insert_many(cur, "INSERT INTO asset_allocations (region_id, asset_type, allocation_pct) VALUES (?, ?, ?);", allocation_rows)

###############################################################################
# Main entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Where to write the SQLite DB (default: synthetic_finance.db)")
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    conn = _connect(args.output)
    try:
        cur = conn.cursor()
        _drop_old_tables(cur)
        _create_tables(cur)
        _populate_tables(cur)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    main()
