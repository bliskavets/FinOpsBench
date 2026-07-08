"""synthetic_db_generator_augmented.py
Creates a more elaborate SQLite database for the inventory-percentage task.  
Compared with the minimal version, this generator:

* Normalises the schema into separate dimension tables (`fiscal_years`,
  `inventory_categories`).
* Adds extra, distractor categories (e.g. *obsolete inventory*) and extra years
  to increase the search space.
* Stores a fine-grained `inventory_breakdown` table for the *raw materials &
  packaging* category, illustrating that the headline figure is itself the sum
  of sub-components.  **Tools in the augmented environment will have to walk
  these tables to obtain the final number.**

Despite the added complexity, the ground-truth numbers for 2007 remain identical
so that the correct answer ("49%") is still derivable – albeit in more hops.

Run with:
    python synthetic_db_generator_augmented.py --output synthetic_finance.db
"""

from __future__ import annotations

import argparse
import random
import sqlite3
from datetime import date
from pathlib import Path
from typing import List, Tuple


# ----------------------------------------------------------------------------
# Helper functions
# ----------------------------------------------------------------------------

def _reset_db(path: Path) -> sqlite3.Connection:
    """(Over)write *path* and return a live SQLite connection."""
    if path.exists():
        path.unlink()
    return sqlite3.connect(path)


# ----------------------------------------------------------------------------
# Schema creation
# ----------------------------------------------------------------------------

def _create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Dimension tables
    cur.execute(
        """
        CREATE TABLE fiscal_years (
            year            INTEGER PRIMARY KEY,
            start_date      TEXT    NOT NULL,
            end_date        TEXT    NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE inventory_categories (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            code        TEXT UNIQUE NOT NULL,   -- e.g. 'raw_materials_and_packaging'
            name        TEXT NOT NULL,          -- human-friendly label
            description TEXT
        );
        """
    )

    # Fact tables
    cur.execute(
        """
        CREATE TABLE inventory_amounts (
            year        INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount      REAL    NOT NULL,   -- in millions of USD
            PRIMARY KEY (year, category_id),
            FOREIGN KEY (year) REFERENCES fiscal_years (year),
            FOREIGN KEY (category_id) REFERENCES inventory_categories (id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE inventory_breakdown (
            year                INTEGER NOT NULL,
            parent_category_id  INTEGER NOT NULL,
            sub_category        TEXT    NOT NULL,
            amount              REAL    NOT NULL,
            PRIMARY KEY (year, parent_category_id, sub_category),
            FOREIGN KEY (year) REFERENCES fiscal_years (year),
            FOREIGN KEY (parent_category_id) REFERENCES inventory_categories (id)
        );
        """
    )

    conn.commit()


# ----------------------------------------------------------------------------
# Data helpers
# ----------------------------------------------------------------------------

def _insert_fiscal_years(conn: sqlite3.Connection, years: List[int]) -> None:
    cur = conn.cursor()
    for y in years:
        start = date(y - 1, 5, 30)  # dummy dates – not important for the task
        end = date(y, 5, 29)
        cur.execute(
            "INSERT INTO fiscal_years(year, start_date, end_date) VALUES (?, ?, ?);",
            (y, start.isoformat(), end.isoformat()),
        )
    conn.commit()


def _insert_categories(conn: sqlite3.Connection, categories: List[Tuple[str, str]]) -> None:
    """Insert (code, name) tuples into *inventory_categories* and return a mapping
    code -> generated id.
    """
    cur = conn.cursor()
    mapping: dict[str, int] = {}
    for code, name in categories:
        cur.execute(
            "INSERT INTO inventory_categories(code, name, description) VALUES (?, ?, ?);",
            (code, name, f"Synthetic description for {name}"),
        )
        mapping[code] = cur.lastrowid
    conn.commit()
    return mapping


def _insert_amounts(conn: sqlite3.Connection, rows: List[Tuple[int, int, float]]):
    conn.executemany(
        "INSERT INTO inventory_amounts(year, category_id, amount) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def _insert_breakdown(
    conn: sqlite3.Connection, rows: List[Tuple[int, int, str, float]]
):
    conn.executemany(
        "INSERT INTO inventory_breakdown(year, parent_category_id, sub_category, amount) VALUES (?, ?, ?, ?);",
        rows,
    )
    conn.commit()


# ----------------------------------------------------------------------------
# Data population logic – THIS is where we embed the crucial numbers.
# ----------------------------------------------------------------------------

def _populate_data(conn: sqlite3.Connection):
    years = [2005, 2006, 2007, 2008, 2009]
    _insert_fiscal_years(conn, years)

    # Define categories (code, human name)
    CATEGORIES = [
        ("raw_materials_and_packaging", "Raw Materials & Packaging"),
        ("work_in_progress", "Work in Progress"),
        ("finished_goods", "Finished Goods"),
        ("supplies_and_other", "Supplies & Other"),
        ("obsolete_inventory", "Obsolete Inventory"),  # distractor
        ("consigned_goods", "Goods on Consignment"),    # distractor
        ("total", "Total Inventories"),
    ]
    cat_id = _insert_categories(conn, CATEGORIES)

    # Helper to generate semi-random distractor values
    def _rand(lo: float, hi: float) -> float:
        return round(random.uniform(lo, hi), 1)

    amounts: List[Tuple[int, int, float]] = []

    # --- Ground-truth data for 2006 & 2007 ---------------------------------
    gt_data = {
        2006: {
            "raw_materials_and_packaging": 985.0,
            "work_in_progress": 97.4,
            "finished_goods": 923.6,
            "supplies_and_other": 124.6,
            "total": 2130.6,
        },
        2007: {
            "raw_materials_and_packaging": 1154.2,
            "work_in_progress": 95.2,
            "finished_goods": 1008.1,
            "supplies_and_other": 91.0,
            "total": 2348.5,
        },
    }

    for year, entries in gt_data.items():
        for code, value in entries.items():
            amounts.append((year, cat_id[code], value))
        # Distractors for each of those years
        amounts.append((year, cat_id["obsolete_inventory"], _rand(10, 60)))
        amounts.append((year, cat_id["consigned_goods"], _rand(5, 40)))

    # --- Synthetic data for other fiscal years -----------------------------
    for year in (2005, 2008, 2009):
        rm = _rand(800, 1400)
        wip = _rand(70, 120)
        fg = _rand(700, 1200)
        sup = _rand(50, 160)
        total = rm + wip + fg + sup  # ignore other cats for total calc
        amounts.extend(
            [
                (year, cat_id["raw_materials_and_packaging"], rm),
                (year, cat_id["work_in_progress"], wip),
                (year, cat_id["finished_goods"], fg),
                (year, cat_id["supplies_and_other"], sup),
                (year, cat_id["obsolete_inventory"], _rand(10, 60)),
                (year, cat_id["consigned_goods"], _rand(5, 40)),
                (year, cat_id["total"], total),
            ]
        )

    _insert_amounts(conn, amounts)

    # ---------------------------------------------------------------------
    # Breakdown for *raw_materials_and_packaging* (only for 2007 to illustrate)
    # ---------------------------------------------------------------------
    breakdown_rows = [
        # year, parent_category_id, sub_category, amount (must sum to 1154.2)
        (2007, cat_id["raw_materials_and_packaging"], "Grain", 410.0),
        (2007, cat_id["raw_materials_and_packaging"], "Fertilizer", 145.0),
        (2007, cat_id["raw_materials_and_packaging"], "Crude Oil", 270.0),
        (2007, cat_id["raw_materials_and_packaging"], "Merchandising Inventory", 329.2),
    ]
    assert abs(sum(r[3] for r in breakdown_rows) - 1154.2) < 1e-3, "Breakdown sums mismatch!"
    _insert_breakdown(conn, breakdown_rows)


# ----------------------------------------------------------------------------
# Entry-point
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (inventories task)")
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite DB file to create/overwrite")
    args = parser.parse_args()

    db_path = Path(args.output)
    conn = _reset_db(db_path)
    try:
        _create_schema(conn)
        _populate_data(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic database created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
