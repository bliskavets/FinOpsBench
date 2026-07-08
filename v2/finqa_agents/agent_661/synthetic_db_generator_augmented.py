import argparse
import sqlite3
from pathlib import Path
import random

"""
Augmented synthetic-database generator for the LIFO-provision scenario (fixed).

The previous version failed when an *old* database that already contained a
`lifo_provisions` table (from the **non-augmented** schema) was present.  The
INSERT statements referred to the new column `period_id`, which, of course,
does not exist in the legacy table – leading to the runtime error:

    sqlite3.OperationalError: table lifo_provisions has no column named period_id

The fix is simple: whenever we (re)create the augmented schema we **drop** any
pre-existing tables that might have incompatible layouts before issuing the new
`CREATE TABLE` statements.  This guarantees that the database is in the
expected state regardless of whether an earlier script already populated it.

The remainder of the logic – inserting companies, fiscal periods, provisions
and assorted noise – is unchanged.
"""

DB_PATH_DEFAULT = "synthetic_finance.db"

# ----------------------------------------------------------------------------
# Reference data for the *correct* answer plus a bit of noise
# ----------------------------------------------------------------------------
SUCCESSOR_PROVISIONS = {2007: 6.1, 2008: 43.9, 2009: 8.0}  # 2009 = distractor
PREDECESSOR_PROVISIONS = {2006: -1.5, 2005: 2.3}
NOISE_OTHER_COST_CATEGORIES = ["warehouse", "freight", "utilities", "marketing"]

# ----------------------------------------------------------------------------
# Schema helpers
# ----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    """(Re)create the augmented schema, force-dropping legacy tables first."""
    cur = conn.cursor()
    # Ensure we start from a clean slate in case an earlier version of the DB exists
    cur.executescript(
        """
        PRAGMA foreign_keys = OFF;  -- drop order matters, disable checks first

        DROP TABLE IF EXISTS other_costs;
        DROP TABLE IF EXISTS lifo_provisions;
        DROP TABLE IF EXISTS fiscal_periods;
        DROP TABLE IF EXISTS companies;

        PRAGMA foreign_keys = ON;
        """
    )

    # Now create fresh tables
    cur.executescript(
        """
        CREATE TABLE companies (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT NOT NULL,
            company_type  TEXT NOT NULL
        );

        CREATE TABLE fiscal_periods (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id   INTEGER NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            label        TEXT,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );

        CREATE TABLE lifo_provisions (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id      INTEGER NOT NULL,
            amount_million REAL NOT NULL,
            entry_kind     TEXT NOT NULL,
            FOREIGN KEY (period_id) REFERENCES fiscal_periods(id)
        );

        CREATE TABLE other_costs (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id      INTEGER NOT NULL,
            category       TEXT NOT NULL,
            amount_million REAL NOT NULL,
            FOREIGN KEY (period_id) REFERENCES fiscal_periods(id)
        );
        """
    )
    conn.commit()


# ----------------------------------------------------------------------------
# Data population helpers
# ----------------------------------------------------------------------------

def _insert_company(cur: sqlite3.Cursor, name: str, ctype: str) -> int:
    cur.execute("INSERT INTO companies (name, company_type) VALUES (?, ?)", (name, ctype))
    return cur.lastrowid


def _insert_fiscal_period(cur: sqlite3.Cursor, company_id: int, year: int) -> int:
    label = f"FY {str(year)[-2:]}"
    cur.execute(
        "INSERT INTO fiscal_periods (company_id, fiscal_year, label) VALUES (?,?,?)",
        (company_id, year, label),
    )
    return cur.lastrowid


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # 1️⃣  Companies
    successor_id = _insert_company(cur, "MergedCo Successor", "successor")
    predecessor_id = _insert_company(cur, "MergedCo Predecessor", "predecessor")
    competitor_id = _insert_company(cur, "OtherRetailer", "competitor")  # noise

    # 2️⃣  Fiscal periods
    successor_periods = {yr: _insert_fiscal_period(cur, successor_id, yr) for yr in [2007, 2008, 2009]}
    predecessor_periods = {yr: _insert_fiscal_period(cur, predecessor_id, yr) for yr in [2005, 2006]}
    competitor_periods = {yr: _insert_fiscal_period(cur, competitor_id, yr) for yr in [2007, 2008, 2009]}

    # 3️⃣  LIFO provisions – core data
    for yr, amt in SUCCESSOR_PROVISIONS.items():
        cur.execute(
            "INSERT INTO lifo_provisions (period_id, amount_million, entry_kind) VALUES (?,?,?)",
            (successor_periods[yr], amt, "provision"),
        )

    for yr, amt in PREDECESSOR_PROVISIONS.items():
        cur.execute(
            "INSERT INTO lifo_provisions (period_id, amount_million, entry_kind) VALUES (?,?,?)",
            (predecessor_periods[yr], amt, "provision" if amt >= 0 else "credit"),
        )

    # Noise: competitor provisions & random adjustments
    for yr in competitor_periods:
        cur.execute(
            "INSERT INTO lifo_provisions (period_id, amount_million, entry_kind) VALUES (?,?,?)",
            (competitor_periods[yr], round(random.uniform(1, 10), 2), "provision"),
        )

    for period_id in successor_periods.values():
        cur.execute(
            "INSERT INTO lifo_provisions (period_id, amount_million, entry_kind) VALUES (?,?,?)",
            (period_id, round(random.uniform(-2, 2), 2), "adjustment"),
        )

    # 4️⃣  Totally irrelevant other cost data (extra noise)
    def _random_other_costs(periods: dict[int, int]):
        for pid in periods.values():
            for cat in NOISE_OTHER_COST_CATEGORIES:
                cur.execute(
                    "INSERT INTO other_costs (period_id, category, amount_million) VALUES (?,?,?)",
                    (pid, cat, round(random.uniform(0.5, 5.0), 2)),
                )

    _random_other_costs(successor_periods)
    _random_other_costs(predecessor_periods)
    _random_other_costs(competitor_periods)

    conn.commit()


# ----------------------------------------------------------------------------
# CLI entry-point
# ----------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Generate (or regenerate) the augmented SQLite database."""
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database for the LIFO provision scenario (fixed).")
    parser.add_argument("--output", default=DB_PATH_DEFAULT, help="Path to the SQLite database (default: synthetic_finance.db)")
    args = parser.parse_args()

    # Ensure parent dir exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    # (Re)build DB
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
