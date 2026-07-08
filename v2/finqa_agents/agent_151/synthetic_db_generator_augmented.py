import argparse
import os
import sqlite3
from pathlib import Path

"""
Synthetic DB Generator – *Augmented Version* (FIXED)
---------------------------------------------------
This corrected version fixes the NOT-NULL constraint violation that occurred
in the previous revision.  The original schema defined
``guarantee_type.category_id`` as NOT NULL but the helper `_get_id()` first
inserted a row **without** a category_id (because it only knew the `name`).
The insertion therefore failed.

The simplest fix is to allow `category_id` to be NULL upon insertion and then
populate it afterwards (we already do an UPDATE immediately after insertion).
All other logic remains unchanged.
"""

###############################################################################
# Schema helpers
###############################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ---- dimension tables ---------------------------------------------------
    cur.execute(
        """
        CREATE TABLE guarantee_category (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL
        );
        """
    )

    #  FIX: category_id is now allowed to be NULL during initial insert
    cur.execute(
        """
        CREATE TABLE guarantee_type (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT UNIQUE NOT NULL,
            category_id     INTEGER,
            FOREIGN KEY (category_id) REFERENCES guarantee_category(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE fiscal_year (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            year    INTEGER UNIQUE NOT NULL
        );
        """
    )

    # ---- fact tables --------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE guarantee_balance (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            guarantee_type_id   INTEGER NOT NULL,
            fiscal_year_id      INTEGER NOT NULL,
            amount_millions     REAL NOT NULL,
            FOREIGN KEY (guarantee_type_id) REFERENCES guarantee_type(id),
            FOREIGN KEY (fiscal_year_id)  REFERENCES fiscal_year(id)
        );
        """
    )

    # Additional commitment tables (noise)
    cur.execute(
        """
        CREATE TABLE commitment_type (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE commitment_balance (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            commitment_type_id  INTEGER NOT NULL,
            fiscal_year_id      INTEGER NOT NULL,
            amount_millions     REAL NOT NULL,
            FOREIGN KEY (commitment_type_id) REFERENCES commitment_type(id),
            FOREIGN KEY (fiscal_year_id)   REFERENCES fiscal_year(id)
        );
        """
    )

    conn.commit()

###############################################################################
# Data seeding helpers
###############################################################################

def _get_id(cur: sqlite3.Cursor, table: str, column: str, value):
    """Return the row id for *value* in *table*; insert if missing."""
    cur.execute(f"SELECT id FROM {table} WHERE {column} = ?", (value,))
    row = cur.fetchone()
    if row:
        return row[0]
    # insert if not found
    cur.execute(f"INSERT INTO {table} ({column}) VALUES (?)", (value,))
    return cur.lastrowid


def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ---- add fiscal years ---------------------------------------------------
    years = [2011, 2012, 2013, 2014]
    for yr in years:
        _get_id(cur, "fiscal_year", "year", yr)

    # ---- guarantee categories & types --------------------------------------
    off_bs_cat_id = _get_id(cur, "guarantee_category", "name", "Off-Balance Sheet Guarantees")

    guarantee_rows = {
        "indemnified securities financing":     {2013: 320_078, 2012: 302_341, 2011: 295_000, 2014: 330_000},
        "stable value protection":               {2013: 24_906,  2012: 33_512,  2011: 30_100,  2014: 22_000},
        "asset purchase agreements":             {2013: 4_685,   2012: 5_063,   2011: 4_900,   2014: 4_400},
        "standby letters of credit":             {2013: 4_612,   2012: 4_552,   2011: 4_600,   2014: 4_700},
        # distractor guarantee types (not in original table)
        "interest rate swaps":                    {2013: 1_200,   2012: 1_150,   2011: 1_180,   2014: 1_260},
        "credit default swaps":                  {2013: 900,     2012: 1_050,   2011: 1_100,   2014: 850},
    }

    for g_type, year_dict in guarantee_rows.items():
        g_type_id = _get_id(cur, "guarantee_type", "name", g_type)
        # link to category (now permissible because column can be NULL initially)
        cur.execute("UPDATE guarantee_type SET category_id = ? WHERE id = ?", (off_bs_cat_id, g_type_id))

        for yr, amt in year_dict.items():
            year_id = _get_id(cur, "fiscal_year", "year", yr)
            cur.execute(
                """
                INSERT INTO guarantee_balance (guarantee_type_id, fiscal_year_id, amount_millions)
                VALUES (?, ?, ?)
                """,
                (g_type_id, year_id, amt),
            )

    # ---- commitments (pure noise) ------------------------------------------
    commitment_types = {
        "unused credit lines": {2013: 21_300, 2012: 17_860, 2011: 18_000, 2014: 22_000},
        "repurchase agreement indemnities": {2013: 5_500, 2012: 5_100, 2011: 5_200, 2014: 5_800},
    }

    for c_type, year_dict in commitment_types.items():
        c_type_id = _get_id(cur, "commitment_type", "name", c_type)
        for yr, amt in year_dict.items():
            year_id = _get_id(cur, "fiscal_year", "year", yr)
            cur.execute(
                "INSERT INTO commitment_balance (commitment_type_id, fiscal_year_id, amount_millions) VALUES (?,?,?)",
                (c_type_id, year_id, amt),
            )

    conn.commit()

###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate the *augmented* synthetic finance SQLite DB (fixed version).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)

    # ensure directory exists
    if db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    # reset previous db if present
    if db_path.exists():
        os.remove(db_path)

    # build the augmented DB
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        seed_data(conn)
        print(f"[augment-db] SQLite database created at {db_path.resolve()}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
