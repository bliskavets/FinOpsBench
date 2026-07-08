import argparse
import os
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
Builds a more elaborate SQLite database that contains the information needed
for the question *as well as* a variety of additional, potentially misleading
rows so that an agent must follow a multi-hop reasoning path (via the
higher-level tools) to derive the correct answer.

Schema
======
1. line_item
   - id              INTEGER  PRIMARY KEY AUTOINCREMENT
   - caption         TEXT     UNIQUE NOT NULL
   - is_tax_related  INTEGER  -- 1 = yes, 0 = no

   A master list of all captions that can appear in a prepaid / current
   assets disclosure.

2. statement_detail
   - id              INTEGER  PRIMARY KEY AUTOINCREMENT
   - year            INTEGER  NOT NULL
   - line_item_id    INTEGER  NOT NULL  -- FK -> line_item(id)
   - amount_kusd     INTEGER  NOT NULL  -- Stored in thousands of USD

   Individual line items for each year.

3. statement_totals
   - year            INTEGER  NOT NULL
   - statement_type  TEXT     NOT NULL  -- e.g. "prepaid_and_other_current_assets"
   - total_kusd      INTEGER  NOT NULL
   PRIMARY KEY (year, statement_type)

   Stores the subtotals / balances that appear as boldface lines in the
   original financial statement.  This design separates detail rows from the
   summary rows so that an agent must stitch them back together using the
   tools layer.

Data Populated
==============
* 2010, 2011, 2012 are populated for the real captions that matter.
* A handful of irrelevant captions (e.g., "inventories", "accounts receivable")
  are inserted to act as distractors.
* Extra statement_type rows ("current_assets_total", etc.) are also included
  to increase complexity.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _init_schema(cur: sqlite3.Cursor):
    cur.execute(
        """
        CREATE TABLE line_item (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            caption TEXT UNIQUE NOT NULL,
            is_tax_related INTEGER NOT NULL CHECK (is_tax_related IN (0,1))
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE statement_detail (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            line_item_id INTEGER NOT NULL,
            amount_kusd INTEGER NOT NULL,
            FOREIGN KEY(line_item_id) REFERENCES line_item(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE statement_totals (
            year INTEGER NOT NULL,
            statement_type TEXT NOT NULL,
            total_kusd INTEGER NOT NULL,
            PRIMARY KEY (year, statement_type)
        );
        """
    )


def _insert_line_items(cur: sqlite3.Cursor) -> dict:
    """Populate line_item table and return mapping caption -> id."""

    line_items: List[Tuple[str, int]] = [
        ("prepaid income tax", 1),
        ("value added tax and other consumption tax receivables", 1),
        ("prepaid operating ground leases", 0),
        ("prepaid assets", 0),
        ("other miscellaneous current assets", 0),
        # Distractor captions (not part of the prepaid disclosure but exist in the DB)
        ("inventories", 0),
        ("accounts receivable", 0),
    ]

    caption_to_id = {}
    for caption, is_tax_related in line_items:
        cur.execute(
            "INSERT INTO line_item (caption, is_tax_related) VALUES (?, ?);",
            (caption, is_tax_related),
        )
        caption_to_id[caption] = cur.lastrowid

    return caption_to_id


def _insert_statement_detail(cur: sqlite3.Cursor, caption_to_id: dict):
    """Populate detailed line-item rows for multiple years."""

    # Helper for brevity
    def row(year, caption, amt):
        return (year, caption_to_id[caption], amt)

    rows: List[Tuple[int, int, int]] = []

    # 2011 — the focal year --------------------------------------------------
    rows.extend(
        [
            row(2011, "prepaid income tax", 31384),
            row(2011, "prepaid operating ground leases", 49585),
            row(2011, "value added tax and other consumption tax receivables", 81276),
            row(2011, "prepaid assets", 28031),
            row(2011, "other miscellaneous current assets", 59997),
            # Distractors
            row(2011, "inventories", 120000),
            row(2011, "accounts receivable", 98000),
        ]
    )

    # 2012 -------------------------------------------------------------------
    rows.extend(
        [
            row(2012, "prepaid income tax", 57665),
            row(2012, "prepaid operating ground leases", 56916),
            row(2012, "value added tax and other consumption tax receivables", 22443),
            row(2012, "prepaid assets", 19037),
            row(2012, "other miscellaneous current assets", 66790),
            # Distractors
            row(2012, "inventories", 125500),
            row(2012, "accounts receivable", 102300),
        ]
    )

    # 2010 (completely irrelevant but adds noise) ---------------------------
    rows.extend(
        [
            row(2010, "prepaid income tax", 28000),
            row(2010, "prepaid operating ground leases", 43000),
            row(2010, "value added tax and other consumption tax receivables", 76000),
            row(2010, "prepaid assets", 21000),
            row(2010, "other miscellaneous current assets", 55000),
            row(2010, "inventories", 110000),
            row(2010, "accounts receivable", 91000),
        ]
    )

    cur.executemany(
        """
        INSERT INTO statement_detail (year, line_item_id, amount_kusd)
        VALUES (?, ?, ?);
        """,
        rows,
    )


def _insert_statement_totals(cur: sqlite3.Cursor):
    """Insert subtotal / balance rows for each year and some extra totals."""

    rows = [
        # prepaids & other current assets (the relevant total)
        (2010, "prepaid_and_other_current_assets", 227000),  # fabricated but consistent-ish
        (2011, "prepaid_and_other_current_assets", 250273),  # per scenario
        (2012, "prepaid_and_other_current_assets", 222851),

        # Additional statement types to serve as red herrings
        (2011, "current_assets_total", 430000),
        (2012, "current_assets_total", 450000),
        (2010, "current_assets_total", 410000),
    ]

    cur.executemany(
        "INSERT INTO statement_totals (year, statement_type, total_kusd) VALUES (?,?,?);",
        rows,
    )


# ---------------------------------------------------------------------------
# Public build function
# ---------------------------------------------------------------------------

def build_database(db_path: str):
    """Create the SQLite database at *db_path* with augmented complexity."""

    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _init_schema(cur)
    captions = _insert_line_items(cur)
    _insert_statement_detail(cur, captions)
    _insert_statement_totals(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to write the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
