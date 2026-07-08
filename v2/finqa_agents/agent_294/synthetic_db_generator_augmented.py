import argparse
import os
import sqlite3
from datetime import date


###############################################################################
# Helper utilities                                                             #
###############################################################################

def create_connection(db_path: str) -> sqlite3.Connection:
    """Create (or overwrite) a SQLite database and return a live connection."""
    # Ensure the directory exists (mainly useful if a custom path is supplied)
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    # Remove the DB if it already exists so we start with a clean slate
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


###############################################################################
# Schema creation                                                              #
###############################################################################

def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ---- reference tables -------------------------------------------------- #
    cur.execute(
        """
        CREATE TABLE currencies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,           -- e.g. 'USD'
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE units (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_code TEXT UNIQUE NOT NULL,      -- e.g. 'USD', 'THOUSAND_USD'
            multiplier_to_usd INTEGER NOT NULL   -- scaling factor (1, 1000, etc.)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE valuation_methods (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            method_code TEXT UNIQUE NOT NULL,    -- 'LIFO', 'FIFO', etc.
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE fiscal_periods (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,        -- 2016, 2015, etc.
            period_end DATE NOT NULL,            -- ISO date of period end
            period_type TEXT NOT NULL           -- 'FY', 'Q1', etc.
        );
        """
    )

    # ---- fact table -------------------------------------------------------- #
    cur.execute(
        """
        CREATE TABLE inventory_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_period_id INTEGER NOT NULL,
            valuation_method_id INTEGER NOT NULL,
            unit_id INTEGER NOT NULL,
            gross_or_net TEXT NOT NULL,          -- 'GROSS', 'NET'
            amount INTEGER NOT NULL,             -- stored in the unit specified (NOT converted!)
            FOREIGN KEY(fiscal_period_id) REFERENCES fiscal_periods(id) ON DELETE CASCADE,
            FOREIGN KEY(valuation_method_id) REFERENCES valuation_methods(id) ON DELETE CASCADE,
            FOREIGN KEY(unit_id) REFERENCES units(id) ON DELETE CASCADE
        );
        """
    )

    conn.commit()


###############################################################################
# Data population                                                              #
###############################################################################

def populate_reference_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # --- currencies & units --- #
    cur.execute("INSERT INTO currencies (code, description) VALUES ('USD', 'U.S. Dollars');")
    cur.executemany(
        "INSERT INTO units (unit_code, multiplier_to_usd) VALUES (?, ?);",
        [
            ("USD", 1),
            ("THOUSAND_USD", 1000),
        ],
    )

    # --- valuation methods --- #
    cur.executemany(
        "INSERT INTO valuation_methods (method_code, description) VALUES (?, ?);",
        [
            ("LIFO", "Last-In, First-Out cost flow assumption"),
            ("FIFO", "First-In, First-Out cost flow assumption"),
        ],
    )

    conn.commit()


def _get_id(cur: sqlite3.Cursor, table: str, column: str, value):
    cur.execute(f"SELECT id FROM {table} WHERE {column} = ?", (value,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Value {value} not found in {table}.{column}")
    return row[0]


def populate_core_data(conn: sqlite3.Connection):
    """Insert the *essential* rows required to eventually compute the answer,
    alongside a variety of distractor rows that are irrelevant but realistic.
    """
    cur = conn.cursor()

    # Helper IDs
    lifo_id = _get_id(cur, "valuation_methods", "method_code", "LIFO")
    fifo_id = _get_id(cur, "valuation_methods", "method_code", "FIFO")
    unit_thk_id = _get_id(cur, "units", "unit_code", "THOUSAND_USD")

    # Insert fiscal year periods (year-end dates are as per scenario)
    fiscal_period_rows = [
        (2014, "2015-01-03", "FY"),
        (2015, "2016-01-02", "FY"),
        (2016, "2016-12-31", "FY"),
        (2017, "2017-12-30", "FY"),  # extra / distractor
    ]
    cur.executemany(
        "INSERT INTO fiscal_periods (fiscal_year, period_end, period_type) VALUES (?, ?, ?);",
        fiscal_period_rows,
    )

    # Retrieve FK ids for the two periods we care about
    cur.execute(
        "SELECT id FROM fiscal_periods WHERE fiscal_year = 2015 AND period_type = 'FY';"
    )
    fy15_id = cur.fetchone()[0]
    cur.execute(
        "SELECT id FROM fiscal_periods WHERE fiscal_year = 2016 AND period_type = 'FY';"
    )
    fy16_id = cur.fetchone()[0]

    # Essential LIFO-NET snapshots (in THOUSANDS of USD)
    lifo_net_rows = [
        (fy15_id, lifo_id, unit_thk_id, "NET", 4_174_768),
        (fy16_id, lifo_id, unit_thk_id, "NET", 4_325_868),
    ]

    # Non-essential / noise rows ------------------------------ #
    # ‑ FIFO NET for same years
    fifo_net_rows = [
        (fy15_id, fifo_id, unit_thk_id, "NET", 4_009_641),
        (fy16_id, fifo_id, unit_thk_id, "NET", 4_120_030),
    ]
    # ‑ Gross balances (inventories before reserves)
    lifo_gross_rows = [
        (fy15_id, lifo_id, unit_thk_id, "GROSS", 4_350_000),
        (fy16_id, lifo_id, unit_thk_id, "GROSS", 4_490_000),
    ]
    # ‑ Additional earlier year rows
    cur.execute(
        "SELECT id FROM fiscal_periods WHERE fiscal_year = 2014 AND period_type = 'FY';"
    )
    fy14_id = cur.fetchone()[0]
    earlier_rows = [
        (fy14_id, lifo_id, unit_thk_id, "NET", 4_085_000),
        (fy14_id, fifo_id, unit_thk_id, "NET", 3_950_000),
    ]

    # Combine and insert all
    cur.executemany(
        """
        INSERT INTO inventory_snapshots (
            fiscal_period_id, valuation_method_id, unit_id, gross_or_net, amount)
        VALUES (?, ?, ?, ?, ?);
        """,
        lifo_net_rows + fifo_net_rows + lifo_gross_rows + earlier_rows,
    )

    conn.commit()


###############################################################################
# Entrypoint                                                                   #
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite DB for inventory scenario"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database will be stored.",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        build_schema(conn)
        populate_reference_tables(conn)
        populate_core_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
