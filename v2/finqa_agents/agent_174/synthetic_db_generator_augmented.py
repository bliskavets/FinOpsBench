import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
Augmented synthetic database generator
-------------------------------------
This script creates a **richer** SQLite database than the minimal one produced in
`synthetic_db_generator.py`.  The goal is to introduce extra hops and
potential distractions for a reasoning agent while *still* keeping the
information required to answer the target question present and coherent.

Schema (augmented)
==================
1. obligation_categories
   ---------------------------------------------------------
   id           INTEGER  PRIMARY KEY AUTOINCREMENT
   code         TEXT     UNIQUE  -- short code e.g. "PUR"
   name         TEXT              -- full descriptive name
   description  TEXT              -- optional human-readable description

2. obligations_detail
   ---------------------------------------------------------
   id               INTEGER  PRIMARY KEY AUTOINCREMENT
   category_id      INTEGER  NOT NULL  REFERENCES obligation_categories(id)
   fiscal_year      INTEGER  NOT NULL
   commitment_type  TEXT              -- e.g. "committed", "expected"
   subcategory      TEXT              -- further split within a category
   amount_mm        REAL     NOT NULL -- amount in **millions** of dollars

   (An index is added on (category_id, fiscal_year) for faster look-ups.)

3. obligations_totals
   ---------------------------------------------------------
   fiscal_year   INTEGER PRIMARY KEY
   total_mm      REAL NOT NULL       -- aggregate contractual obligations

Why this schema adds complexity
===============================
*  Information that used to reside in a single row (purchase obligations
   amount) is now split across **two sub-rows** ("raw_materials" & "services").
   An agent must therefore *aggregate* within a category to recover the
   figure.
*  Amounts for **multiple fiscal years** are inserted, so an agent must filter
   by `fiscal_year = 2010` rather than blindly summing everything.
*  Additional irrelevant categories and rows (e.g. uncommitted amounts,
   obligations for 2011+) are present as decoys.
"""

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # -- Table: obligation_categories
    cur.execute(
        """
        CREATE TABLE obligation_categories (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            code         TEXT UNIQUE NOT NULL,
            name         TEXT NOT NULL,
            description  TEXT
        )
        """
    )

    # -- Table: obligations_detail
    cur.execute(
        """
        CREATE TABLE obligations_detail (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id      INTEGER NOT NULL,
            fiscal_year      INTEGER NOT NULL,
            commitment_type  TEXT,
            subcategory      TEXT,
            amount_mm        REAL NOT NULL,
            FOREIGN KEY (category_id) REFERENCES obligation_categories(id)
        )
        """
    )
    cur.execute("CREATE INDEX idx_obl_cat_year ON obligations_detail(category_id, fiscal_year)")

    # -- Table: obligations_totals (pre-computed totals per year)
    cur.execute(
        """
        CREATE TABLE obligations_totals (
            fiscal_year  INTEGER PRIMARY KEY,
            total_mm     REAL NOT NULL
        )
        """
    )

    conn.commit()


def seed_category_table(cur) -> None:
    """Insert the canonical contractual-obligation categories."""
    categories: List[Tuple[str, str, str]] = [
        ("LTD", "long_term_debt", "Long-term notes and bonds payable"),
        ("FIX", "fixed_rate_interest", "Interest on fixed-rate debt"),
        ("OPL", "operating_leases", "Future minimum lease payments"),
        ("PUR", "purchase_obligations", "Firm purchase commitments to suppliers"),
        ("MISC", "miscellaneous", "Miscellaneous / other obligations"),
    ]
    cur.executemany(
        "INSERT INTO obligation_categories(code, name, description) VALUES(?, ?, ?)",
        categories,
    )


def get_category_id(cur, code: str) -> int:
    row = cur.execute("SELECT id FROM obligation_categories WHERE code = ?", (code,)).fetchone()
    if row is None:
        raise RuntimeError(f"Category code '{code}' not found (call seed_category_table first)")
    return row[0]


def seed_details_table(cur) -> None:
    """Populate obligations_detail with both relevant and distracting rows."""
    # First obtain category IDs
    cat_ids = {code: get_category_id(cur, code) for code in ["LTD", "FIX", "OPL", "PUR", "MISC"]}

    detail_rows: List[Tuple[int, int, str, str, float]] = []

    # ---------------- Year 2010 (relevant year) ----------------
    detail_rows += [
        (cat_ids["LTD"], 2010, "committed", "principal", 261.0),
        (cat_ids["FIX"], 2010, "committed", "interest", 22.4),
        (cat_ids["OPL"], 2010, "committed", "lease_payments", 30.2),
        # Purchase obligations split across two subcategories
        (cat_ids["PUR"], 2010, "committed", "raw_materials", 25.0),
        (cat_ids["PUR"], 2010, "committed", "services", 20.5),  # 25.0 + 20.5 = 45.5
    ]

    # ---------------- Year 2011 (irrelevant but realistic) -----
    detail_rows += [
        (cat_ids["LTD"], 2011, "committed", "principal", 250.0),
        (cat_ids["FIX"], 2011, "committed", "interest", 20.0),
        (cat_ids["OPL"], 2011, "committed", "lease_payments", 35.0),
        (cat_ids["PUR"], 2011, "committed", "raw_materials", 27.0),
        (cat_ids["PUR"], 2011, "committed", "services", 23.0),
        (cat_ids["MISC"], 2011, "expected", "placeholder", 15.0),
    ]

    # ---------------- Uncommitted / expected rows (decoys) -----
    detail_rows += [
        (cat_ids["PUR"], 2010, "expected", "contingent", 10.0),  # NOT part of committed obligations
        (cat_ids["MISC"], 2010, "expected", "placeholder", 5.0),
    ]

    cur.executemany(
        """
        INSERT INTO obligations_detail(
            category_id, fiscal_year, commitment_type, subcategory, amount_mm
        ) VALUES(?, ?, ?, ?, ?)
        """,
        detail_rows,
    )


def seed_totals_table(cur) -> None:
    totals_rows = [
        (2010, 359.1),  # relevant total
        (2011, 370.0),  # made-up total for distraction
    ]
    cur.executemany(
        "INSERT INTO obligations_totals(fiscal_year, total_mm) VALUES(?, ?)", totals_rows
    )


def seed_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    seed_category_table(cur)
    seed_details_table(cur)
    seed_totals_table(cur)
    conn.commit()


def build_database(output_path: Path) -> None:
    if output_path.exists():
        output_path.unlink()  # recreate from scratch to ensure deterministic state

    conn = sqlite3.connect(str(output_path))
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written.",
    )
    args = parser.parse_args()
    build_database(Path(args.output))


if __name__ == "__main__":
    main()
