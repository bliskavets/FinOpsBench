import argparse
import os
import sqlite3
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py
===================================
Builds a richer / noisier SQLite database than the minimal version created in
`synthetic_db_generator.py`.  The goal of this *augmented* database is to make
retrieving the information necessary to answer the question require more
reasoning steps while still leaving a clean path to the correct data.

Schema Overview
---------------
1. categories
       id INTEGER  – surrogate primary key
       label TEXT  – unique human-readable obligation name

2. obligation_amounts
       year INTEGER              – fiscal year (e.g. 2006)
       category_id INTEGER       – FK → categories(id)
       amount_thousands INTEGER  – book value in thousands
       classification TEXT       – one of { 'long_term', 'current_component',
                                        'short_term_only', 'noise' }
       PRIMARY KEY (year, category_id)

   •  The same obligation *category* may appear in multiple years.
   •  Only rows whose classification = 'long_term' or 'current_component' are
      necessary for solving the task, but other rows are inserted to act as
      distractors.

3. year_summary
       year INTEGER PRIMARY KEY  – fiscal year
       total_outstanding INTEGER – aggregate of long-term amounts for the year
       current_component INTEGER – aggregate of current portion amounts

Data Highlights Specific to 2006 (the year relevant to the question)
--------------------------------------------------------------------
• Each of the obligation rows from the disclosure table is inserted with
  classification = 'long_term'.
• The value 253,907 ("less current portion of other long-term obligations") is
  inserted with classification = 'current_component'.
• The values in year_summary for 2006 are set to total_outstanding = 3,543,016
  and current_component = 253,907 so that an agent can either:
      (a) look up totals directly in year_summary, or
      (b) aggregate the granular rows itself.

Additional noise is added via:
  – Extra fiscal years (2004, 2005, 2007)
  – Categories that do not relate to long-term financing (e.g. "accrued payroll")
  – Rows with classification = 'noise' or 'short_term_only'

The database file is written to the path supplied via --output (default:
`synthetic_finance.db`).
"""

# ---------------------------------------------------------------------------
# Core data taken from the disclosure (amounts already expressed in thousands)
# ---------------------------------------------------------------------------
CORE_2006_ROWS: List[Tuple[str, int]] = [
    ("american tower credit facility", 1_000_000),
    ("spectrasite credit facility", 725_000),
    ("senior subordinated notes", 325_075),
    ("senior subordinated discount notes net of discount and warrant valuation", 0),  # none outstanding in 2006
    ("senior notes net of discount and premium", 728_507),
    ("convertible notes net of discount", 704_596),
    ("notes payable and capital leases", 59_838),
]
TOTAL_2006 = 3_543_016
CURRENT_2006 = 253_907  # "less current portion of other long-term obligations"

# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def execmany(cur: sqlite3.Cursor, sql: str, seq: List[Tuple]):
    """Small wrapper to keep the main code slightly tidier."""
    cur.executemany(sql, seq)


def build_database(db_path: str):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    # (Re)create the SQLite file afresh each time.
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Drop pre-existing tables to make reruns idempotent.
        cur.executescript(
            """
            DROP TABLE IF EXISTS year_summary;
            DROP TABLE IF EXISTS obligation_amounts;
            DROP TABLE IF EXISTS categories;
            """
        )

        # ------------------------------------------------------------------
        # Schema creation
        # ------------------------------------------------------------------
        cur.executescript(
            """
            CREATE TABLE categories (
                id     INTEGER PRIMARY KEY AUTOINCREMENT,
                label  TEXT NOT NULL UNIQUE
            );

            CREATE TABLE obligation_amounts (
                year              INTEGER  NOT NULL,
                category_id       INTEGER  NOT NULL,
                amount_thousands  INTEGER  NOT NULL,
                classification    TEXT     NOT NULL,
                PRIMARY KEY (year, category_id),
                FOREIGN KEY (category_id) REFERENCES categories(id)
            );

            CREATE TABLE year_summary (
                year               INTEGER PRIMARY KEY,
                total_outstanding  INTEGER NOT NULL,
                current_component  INTEGER NOT NULL
            );
            """
        )

        # ------------------------------------------------------------------
        # Helper to resolve (and lazily insert) category labels -> IDs
        # ------------------------------------------------------------------
        def get_cat_id(label: str) -> int:
            cur.execute("SELECT id FROM categories WHERE label = ?;", (label,))
            row = cur.fetchone()
            if row is not None:
                return row[0]
            # Insert new category
            cur.execute("INSERT INTO categories(label) VALUES(?);", (label,))
            return cur.lastrowid

        # ------------------------------------------------------------------
        # Insert *real* 2006 long-term rows
        # ------------------------------------------------------------------
        long_term_rows = [
            (2006, get_cat_id(lbl), amt, "long_term") for lbl, amt in CORE_2006_ROWS
        ]
        execmany(
            cur,
            "INSERT INTO obligation_amounts(year, category_id, amount_thousands, classification) VALUES (?,?,?,?);",
            long_term_rows,
        )

        # Insert current component for 2006
        current_cat_id = get_cat_id("less current portion of other long-term obligations")
        cur.execute(
            "INSERT INTO obligation_amounts(year, category_id, amount_thousands, classification) VALUES (?,?,?,?);",
            (2006, current_cat_id, CURRENT_2006, "current_component"),
        )

        # Commit so far to make IDs visible if needed downstream.
        conn.commit()

        # ------------------------------------------------------------------
        # Populate other years with both useful and distracting data
        # ------------------------------------------------------------------
        def bulk_insert_other_year(year: int, total: int, current: int):
            # A fake set of three long-term categories (smaller than reality)
            cats = [
                (f"revolver facility – tranche {year%3+1}", int(total * 0.4)),
                (f"subordinated notes series {year}", int(total * 0.35)),
                (f"convertible debentures {year}", int(total * 0.25)),
            ]
            rows = [
                (year, get_cat_id(lbl), amt, "long_term") for lbl, amt in cats
            ]
            execmany(
                cur,
                "INSERT INTO obligation_amounts(year, category_id, amount_thousands, classification) VALUES (?,?,?,?);",
                rows,
            )
            # Current component
            cur.execute(
                "INSERT INTO obligation_amounts(year, category_id, amount_thousands, classification) VALUES (?,?,?,?);",
                (
                    year,
                    get_cat_id("current maturities of long-term debt"),
                    current,
                    "current_component",
                ),
            )
            # Extra noise: short-term only obligations (do *not* flow into totals)
            cur.execute(
                "INSERT INTO obligation_amounts(year, category_id, amount_thousands, classification) VALUES (?,?,?,?);",
                (
                    year,
                    get_cat_id("accrued payroll"),
                    int(total * 0.05),
                    "short_term_only",
                ),
            )
            # Noise row that looks long-term but flagged as 'noise' so that any
            # diligent agent must read the classification column.
            cur.execute(
                "INSERT INTO obligation_amounts(year, category_id, amount_thousands, classification) VALUES (?,?,?,?);",
                (
                    year,
                    get_cat_id("intercompany loan (eliminated in consolidation)"),
                    int(total * 0.1),
                    "noise",
                ),
            )
            # Finally the year summary row
            cur.execute(
                "INSERT INTO year_summary(year, total_outstanding, current_component) VALUES (?,?,?);",
                (year, total, current),
            )

        # Years 2004, 2005, 2007 as decoys
        bulk_insert_other_year(2004, 2_850_000, 120_000)
        bulk_insert_other_year(2005, 3_613_429, 162_153)
        bulk_insert_other_year(2007, 3_750_000, 210_000)

        # ------------------------------------------------------------------
        # Insert the 2006 summary row after all categories are present
        # ------------------------------------------------------------------
        cur.execute(
            "INSERT INTO year_summary(year, total_outstanding, current_component) VALUES (?,?,?);",
            (2006, TOTAL_2006, CURRENT_2006),
        )

        conn.commit()
        print(f"[synthetic_db_generator_augmented] Database successfully written to: {db_path}")


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
