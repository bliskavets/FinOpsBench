import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* database generator creates a significantly richer
SQLite schema than the initial environment.  The goal is to lengthen
and obscure the reasoning path an agent must follow to answer the
question:
    "What percentage of the total contractual obligations at the end of
     fiscal 2007 are comprised of long-term debt?"

Changes vs. the simple DB:
  • The single flat table has been decomposed into multiple linked
    tables (3-normal-form-ish):
        1. obligation_categories       (category_id PK, name)
        2. obligations_summary         (fiscal_year, category_id, total)
        3. obligations_breakdown       (fiscal_year, category_id, bucket, amount)
  • Additional *distractor* data (irrelevant categories & fiscal years)
    is inserted to mislead naïve enumeration strategies.
  • A small metadata table (fiscal_year_info) is added purely as noise.

The correct information required to answer the question is still
present, but now it is buried among other records and requires joining
multiple tables.
"""

# ---------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------

def _exec_many(conn: sqlite3.Connection, sql: str, rows: List[Tuple]):
    cur = conn.cursor()
    cur.executemany(sql, rows)
    conn.commit()


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Category dimension
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligation_categories (
            category_id   INTEGER PRIMARY KEY,
            name          TEXT UNIQUE NOT NULL
        );
        """
    )

    # Summary by fiscal year × category
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligations_summary (
            fiscal_year   INTEGER NOT NULL,
            category_id   INTEGER NOT NULL,
            total         REAL    NOT NULL,    -- in millions USD
            PRIMARY KEY (fiscal_year, category_id),
            FOREIGN KEY (category_id) REFERENCES obligation_categories(category_id)
        );
        """
    )

    # Bucketised breakdown (<1yr, 1-3yrs, 3-5yrs, >5yrs)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligations_breakdown (
            fiscal_year   INTEGER NOT NULL,
            category_id   INTEGER NOT NULL,
            bucket        TEXT    NOT NULL,   -- e.g. '<1', '1-3', '3-5', '>5'
            amount        REAL    NOT NULL,   -- in millions USD
            PRIMARY KEY (fiscal_year, category_id, bucket),
            FOREIGN KEY (category_id) REFERENCES obligation_categories(category_id)
        );
        """
    )

    # Totally irrelevant metadata table – pure distraction
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_year_info (
            fiscal_year   INTEGER PRIMARY KEY,
            reporting_currency TEXT,
            note TEXT
        );
        """
    )
    conn.commit()


def insert_seed_data(conn: sqlite3.Connection):
    """Populate tables with both the necessary and distractor rows."""

    # 1. Obligation categories (master data)
    categories = [
        (1, "long-term debt"),
        (2, "lease obligations"),
        (3, "purchase obligations"),
        # distractors
        (4, "interest obligations"),
        (5, "capital expenditure commitments"),
    ]
    _exec_many(
        conn,
        "INSERT OR IGNORE INTO obligation_categories(category_id, name) VALUES (?, ?)",
        categories,
    )

    # 2. Obligations SUMMARY table --------------------------------------------------
    # (fiscal_year, category_id, total in millions USD)
    summary_rows = [
        # --------------  Fiscal 2007 --------------
        (2007, 1, 3575.4),
        (2007, 2, 456.6),
        (2007, 3, 188.4),
        # Fake / not part of the original disclosure
        (2007, 4, 312.0),  # made-up number
        (2007, 5, 250.0),
        # --------------  Fiscal 2006 (distractors) --------------
        (2006, 1, 3820.0),
        (2006, 2, 475.0),
        (2006, 3, 195.0),
        (2006, 4, 330.0),
        (2006, 5, 265.0),
        # --------------  Fiscal 2008 (more noise) --------------
        (2008, 1, 3400.0),
        (2008, 2, 480.0),
        (2008, 3, 200.0),
        (2008, 4, 300.0),
        (2008, 5, 275.0),
    ]
    _exec_many(
        conn,
        """
        INSERT OR REPLACE INTO obligations_summary
        (fiscal_year, category_id, total) VALUES (?, ?, ?)""",
        summary_rows,
    )

    # 3. Breakdown table ------------------------------------------------------------
    # Each category/year gets 4 bucket rows.  For 2007 we use the *true* numbers
    # from the source text; for other years we insert plausible yet irrelevant
    # filler.

    breakdown_rows = [
        # FY 2007 – LONG-TERM DEBT (category_id=1)
        (2007, 1, "<1", 18.2),
        (2007, 1, "1-3", 48.5),
        (2007, 1, "3-5", 1226.9),
        (2007, 1, ">5", 2281.8),
        # FY 2007 – LEASE OBLIGATIONS (category_id=2)
        (2007, 2, "<1", 79.4),
        (2007, 2, "1-3", 137.3),
        (2007, 2, "3-5", 92.4),
        (2007, 2, ">5", 147.5),
        # FY 2007 – PURCHASE OBLIGATIONS (category_id=3)
        (2007, 3, "<1", 57.5),
        (2007, 3, "1-3", 69.0),
        (2007, 3, "3-5", 59.0),
        (2007, 3, ">5", 2.9),
        # FY 2007 – Interest obligations (distractor)
        (2007, 4, "<1", 20.0),
        (2007, 4, "1-3", 60.0),
        (2007, 4, "3-5", 90.0),
        (2007, 4, ">5", 142.0),
        # FY 2007 – CapEx commitments (distractor)
        (2007, 5, "<1", 30.0),
        (2007, 5, "1-3", 70.0),
        (2007, 5, "3-5", 85.0),
        (2007, 5, ">5", 65.0),

        # ------------------  Other fiscal years (noise) ------------------
        # FY 2006 – long-term debt
        (2006, 1, "<1", 20.0),
        (2006, 1, "1-3", 55.0),
        (2006, 1, "3-5", 1350.0),
        (2006, 1, ">5", 2395.0),
        # FY 2008 – long-term debt
        (2008, 1, "<1", 16.0),
        (2008, 1, "1-3", 45.0),
        (2008, 1, "3-5", 1150.0),
        (2008, 1, ">5", 2189.0),
    ]
    _exec_many(
        conn,
        """
        INSERT OR REPLACE INTO obligations_breakdown
        (fiscal_year, category_id, bucket, amount) VALUES (?, ?, ?, ?)""",
        breakdown_rows,
    )

    # 4. Fiscal-year metadata (completely superfluous)
    fy_info_rows = [
        (2006, "USD", "Pre-spin reporting year"),
        (2007, "USD", "Primary year of interest"),
        (2008, "USD", "First year post-restructuring"),
    ]
    _exec_many(
        conn,
        "INSERT OR REPLACE INTO fiscal_year_info VALUES (?, ?, ?)",
        fy_info_rows,
    )


def build_database(path: Path):
    conn = sqlite3.connect(path)
    try:
        create_schema(conn)
        insert_seed_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Create an augmented synthetic finance SQLite database.)"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite DB",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    build_database(db_path)
    print(f"Augmented synthetic finance DB created at {db_path}")


if __name__ == "__main__":
    main()
