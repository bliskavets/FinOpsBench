import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""synthetic_db_generator_augmented.py
-------------------------------------------------
Creates a richer, more granular SQLite database than the one produced in the
baseline environment.  The schema introduces additional indirection layers and
numerous irrelevant (distractor) rows so that an agent must traverse several
hops to retrieve the pieces of information that matter for answering the
question.

Schema Overview
---------------
1. financial_categories
      id          INTEGER  PK
      name        TEXT     -- e.g. "Total Premiums & ASO Fees"
      description TEXT

2. revenue_items
      id          INTEGER  PK
      description TEXT     -- e.g. "Tricare Administrative Services Fees"
      amount      REAL     -- numeric value
      unit        TEXT     -- "million" / "billion"

3. revenue_percentages
      item_id     INTEGER  FK -> revenue_items.id
      category_id INTEGER  FK -> financial_categories.id
      percentage  REAL     -- percentage (e.g. 0.4 means 0.4 %)
      PRIMARY KEY (item_id, category_id)

The separation between *amount* and *percentage* information (tables 2 ↔ 3)
forces an agent to combine data from multiple tables.
"""

# ---------------------------------------------------------------------------
# Data to be inserted
# ---------------------------------------------------------------------------

def _category_rows() -> List[Tuple[str, str]]:
    return [
        ("Total Premiums & ASO Fees", "Aggregate of premiums and ASO fees for all programs."),
        ("Total Revenue", "Company-wide total revenue irrespective of segment."),
        ("Operating Expenses", "All operating cost line items."),
    ]


def _revenue_item_rows() -> List[Tuple[str, float, str]]:
    """Return the core revenue items.

    Besides the two items required for the answer, we add several distractor
    rows belonging to multiple categories.
    """
    return [
        # Key items for the question (belong to "Total Premiums & ASO Fees")
        ("Tricare Administrative Services Fees", 50.1, "million"),
        ("Tricare Premium Revenues",            2.4,  "billion"),

        # Extras in the same category – irrelevant but misleading
        ("Dental Premium Revenues",             0.95, "billion"),
        ("Vision Premium Revenues",             0.47, "billion"),

        # Items for other categories
        ("Government Contracts Revenue",        6.3,  "billion"),
        ("Commercial Premium Revenues",        10.0,  "billion"),
        ("Pharmacy Benefit Management Fees",    0.21, "billion"),
        ("IT Infrastructure Expenses",          0.44, "billion"),
        ("Sales & Marketing Expenses",          1.8,  "billion"),
    ]


def _percentage_rows(cat_id_map: dict, item_id_offset: int = 1):
    """Build the (item_id, category_id, percentage) tuples.

    *item_id_offset* is the first AUTOINCREMENT value SQLite will assign.  We
    know it starts at 1.
    """
    # Pre-computed mapping from description -> percentage for the important
    # category (all other percentages are arbitrary distractors that do NOT
    # sum to 100 %, on purpose).
    premiums_pct = {
        "Tricare Administrative Services Fees": 0.4,
        "Tricare Premium Revenues":            16.9,
        "Dental Premium Revenues":              4.2,
        "Vision Premium Revenues":              2.1,
    }

    # For other categories we simply assign made-up values.
    other_pct = {
        "Government Contracts Revenue":         ("Total Revenue", 8.1),
        "Commercial Premium Revenues":          ("Total Revenue", 12.6),
        "Pharmacy Benefit Management Fees":    ("Total Revenue", 0.4),
        "IT Infrastructure Expenses":          ("Operating Expenses", 3.9),
        "Sales & Marketing Expenses":          ("Operating Expenses", 15.2),
    }

    tuples = []
    # Build map of description -> item_id (based on insertion order)
    all_items = _revenue_item_rows()
    desc_to_id = {desc: idx + item_id_offset for idx, (desc, *_rest) in enumerate(all_items)}

    # Populate for the "Total Premiums & ASO Fees" category
    tot_cat_id = cat_id_map["Total Premiums & ASO Fees"]
    for desc, pct in premiums_pct.items():
        tuples.append((desc_to_id[desc], tot_cat_id, pct))

    # Populate for the other categories
    for desc, (cat_name, pct) in other_pct.items():
        tuples.append((desc_to_id[desc], cat_id_map[cat_name], pct))

    return tuples

# ---------------------------------------------------------------------------
# DB creation logic
# ---------------------------------------------------------------------------

def create_augmented_db(db_path: str):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # -------------------------------------------------------------------
    # Drop any existing objects (idempotency)
    # -------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = OFF;
        DROP TABLE IF EXISTS revenue_percentages;
        DROP TABLE IF EXISTS revenue_items;
        DROP TABLE IF EXISTS financial_categories;
        PRAGMA foreign_keys = ON;
        """
    )

    # -------------------------------------------------------------------
    # Create tables
    # -------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE financial_categories (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE,
            description TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE revenue_items (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL UNIQUE,
            amount      REAL NOT NULL,
            unit        TEXT NOT NULL CHECK(unit IN ('million','billion'))
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE revenue_percentages (
            item_id     INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            percentage  REAL NOT NULL,
            PRIMARY KEY (item_id, category_id),
            FOREIGN KEY (item_id) REFERENCES revenue_items(id) ON DELETE CASCADE,
            FOREIGN KEY (category_id) REFERENCES financial_categories(id) ON DELETE CASCADE
        )
        """
    )

    # -------------------------------------------------------------------
    # Insert data
    # -------------------------------------------------------------------
    # 1) Financial categories
    cat_rows = _category_rows()
    cur.executemany("INSERT INTO financial_categories (name, description) VALUES (?, ?)", cat_rows)

    # Build name -> id mapping for later use
    cur.execute("SELECT id, name FROM financial_categories")
    cat_id_map = {name: cid for cid, name in cur.fetchall()}

    # 2) Revenue items
    item_rows = _revenue_item_rows()
    cur.executemany("INSERT INTO revenue_items (description, amount, unit) VALUES (?, ?, ?)", item_rows)

    # 3) Percentages (requires knowledge of item & category IDs)
    pct_tuples = _percentage_rows(cat_id_map)
    cur.executemany(
        "INSERT INTO revenue_percentages (item_id, category_id, percentage) VALUES (?, ?, ?)",
        pct_tuples,
    )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Destination path of the DB file.")
    args = parser.parse_args()

    create_augmented_db(args.output)
