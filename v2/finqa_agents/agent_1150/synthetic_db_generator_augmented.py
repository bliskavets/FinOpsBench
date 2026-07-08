import argparse
import os
import sqlite3
from datetime import date

"""
Augmented synthetic database generator (FIXED VERSION)
------------------------------------------------------
The previous attempt failed because the column name used during data insertion
(`amount_thousands`) did not match the column created in the *existing* DB.
The original minimal DB already contained a table named `acquisition_components`
with a column called **`amount`**.  Because `CREATE TABLE IF NOT EXISTS` was
used, the old table definition remained and the new column was never created,
leading to an `OperationalError` at insert-time.

This revised script guarantees a clean, compatible schema by:
1. **Dropping** any pre-existing tables whose layout might conflict.
2. Re-creating the required tables with the *canonical* column name
   `amount` (units = thousands of USD).

Running this script will therefore succeed even if an earlier minimal DB is
already present at the target path.
"""

###############################################################################
# SCHEMA BUILDERS
###############################################################################

def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ----- Ensure a clean slate ------------------------------------------------
    cur.execute("DROP TABLE IF EXISTS component_categories;")
    cur.execute("DROP TABLE IF EXISTS acquisition_components;")
    cur.execute("DROP TABLE IF EXISTS acquisitions;")

    # ----- Master acquisitions table ------------------------------------------
    cur.execute(
        """
        CREATE TABLE acquisitions (
            acquisition_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_code TEXT    NOT NULL UNIQUE,
            description      TEXT    NOT NULL,
            acquisition_date DATE    NOT NULL
        );
        """
    )

    # ----- Detailed component lines -------------------------------------------
    cur.execute(
        """
        CREATE TABLE acquisition_components (
            component_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id INTEGER NOT NULL,
            component_name TEXT    NOT NULL,
            amount         REAL    NOT NULL,  -- amounts are stored in *thousands*
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(acquisition_id)
        );
        """
    )

    # ----- Category noise table ------------------------------------------------
    cur.execute(
        """
        CREATE TABLE component_categories (
            category_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            component_name  TEXT UNIQUE,
            category_label  TEXT
        );
        """
    )

    conn.commit()

###############################################################################
# DATA POPULATION
###############################################################################

def insert_acquisition(cur, code: str, description: str, acq_date: date) -> int:
    cur.execute(
        """
        INSERT INTO acquisitions (acquisition_code, description, acquisition_date)
        VALUES (?, ?, ?)
        """,
        (code, description, acq_date.isoformat()),
    )
    return cur.lastrowid


def insert_components(cur, acquisition_id: int, rows):
    """Insert multiple (name, amount_thousands) rows for a given acquisition."""
    cur.executemany(
        """
        INSERT INTO acquisition_components (acquisition_id, component_name, amount)
        VALUES (?, ?, ?)
        """,
        [(acquisition_id, name, amt) for name, amt in rows],
    )


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ------------------ Relevant acquisition: FIS Gaming Business -------------
    fis_id = insert_acquisition(
        cur,
        code="FIS_GAMING",
        description="Acquisition of certain assets of Certegy Check Services' gaming business",
        acq_date=date(2015, 6, 1),
    )

    fis_components = [
        ("customer_related_intangible_assets", 143_400),
        ("liabilities", -150),
        ("goodwill", 94_250),
        # Noise / additional components
        ("technology_assets", 10_300),
        ("trade_names", 5_000),
        ("total_purchase_consideration", 237_500),
    ]
    insert_components(cur, fis_id, fis_components)

    # ------------------------- Irrelevant acquisitions ------------------------
    abc_id = insert_acquisition(
        cur,
        code="ABC_TECH",
        description="Acquisition of ABC Technology Solutions",
        acq_date=date(2018, 1, 15),
    )
    insert_components(
        cur,
        abc_id,
        [
            ("customer_related_intangible_assets", 55_000),
            ("goodwill", 35_000),
            ("liabilities", -2_500),
            ("total_purchase_consideration", 87_500),
        ],
    )

    xyz_id = insert_acquisition(
        cur,
        code="XYZ_PAY",
        description="Merger with XYZ Payment Services",
        acq_date=date(2019, 9, 30),
    )
    insert_components(
        cur,
        xyz_id,
        [
            ("customer_related_intangible_assets", 120_000),
            ("goodwill", 80_000),
            ("liabilities", -10_000),
            ("noncontrolling_interest", 5_000),
            ("total_purchase_consideration", 195_000),
        ],
    )

    # -------------- Component category noise ---------------------------------
    cur.executemany(
        """
        INSERT OR IGNORE INTO component_categories (component_name, category_label)
        VALUES (?, ?)
        """,
        [
            ("customer_related_intangible_assets", "intangible"),
            ("technology_assets", "intangible"),
            ("trade_names", "intangible"),
            ("goodwill", "goodwill"),
            ("liabilities", "liability"),
            ("noncontrolling_interest", "equity_adjustment"),
            ("total_purchase_consideration", "rolled_up_total"),
        ],
    )

    conn.commit()

###############################################################################
# ENTRY-POINT
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic SQLite DB for the acquisition scenario (fixed version)."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    # Ensure output directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # Create / overwrite DB file
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        build_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
