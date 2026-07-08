import argparse
import sqlite3
import random
from pathlib import Path

"""
Augmented Synthetic Database Generator
--------------------------------------
This generator creates a richer SQLite schema than the simple version used in
`synthetic_db_generator.py`.  The goal is to introduce *decoy* data and an
additional layer of indirection so that an LLM-based agent has to reason across
multiple tables (valuation methods, categories, inventory values) rather than
reading a single row.

Schema
------
1. valuation_methods
   id          INTEGER PRIMARY KEY
   name        TEXT UNIQUE        -- e.g. "fifo", "lifo"
   description TEXT

2. inventory_categories
   id          INTEGER PRIMARY KEY
   name        TEXT UNIQUE        -- e.g. "merchandise", "product_core"
   description TEXT

3. inventory_values
   id                    INTEGER PRIMARY KEY
   year                  INTEGER              -- fiscal year (e.g. 2013)
   valuation_method_id   INTEGER              -- FK -> valuation_methods.id
   category_id           INTEGER              -- FK -> inventory_categories.id
   is_net                INTEGER              -- 1 for net, 0 for gross or other
   amount                INTEGER              -- stored in raw dollars (no commas / $)
   FOREIGN KEY (valuation_method_id) REFERENCES valuation_methods(id)
   FOREIGN KEY (category_id)          REFERENCES inventory_categories(id)

The **answer-critical** rows are:
  * year = 2013, valuation_method = "fifo",  category = "merchandise", is_net = 1, amount = 2 424 795
  * year = 2013, valuation_method = "lifo",  category = "merchandise", is_net = 1, amount = 2 556 557

Everything else is filler/decoy data to increase complexity.
"""

# ---------------------------------------------------------------------------
# Hard-coded constants for the answer-relevant data
# ---------------------------------------------------------------------------
ANSWER_DATA = {
    "year": 2013,
    "fifo_net_merchandise": 2_424_795,
    "lifo_net_merchandise": 2_556_557,
}

VALUATION_METHODS = [
    (1, "fifo", "First-in, First-out cost flow assumption"),
    (2, "lifo", "Last-in, First-out cost flow assumption"),
    (3, "weighted_avg", "Weighted average cost method"),
]

INVENTORY_CATEGORIES = [
    (1, "merchandise", "Finished goods held for resale"),
    (2, "product_core", "Non-consumable portion of certain parts/batteries"),
    (3, "overhead", "Allocated purchasing & warehousing costs"),
]

# ---------------------------------------------------------------------------
# Helper functions to manufacture decoy rows
# ---------------------------------------------------------------------------

def _random_amount(base: int, variation_pct: float = 0.25) -> int:
    """Return *base* perturbed by ±variation_pct (approximately)."""
    delta = base * variation_pct
    return int(base + random.uniform(-delta, delta))


def _generate_decoy_rows() -> list[tuple]:
    """Create additional inventory_values rows that are NOT required for the answer.

    We add different years, categories and valuation methods.
    """
    rows = []
    years = [2011, 2012, 2013, 2014]
    for yr in years:
        for (vm_id, vm_name, _desc) in VALUATION_METHODS:
            for (cat_id, cat_name, _d2) in INVENTORY_CATEGORIES:
                # Skip the two answer-critical rows (we'll insert them explicitly)
                if yr == ANSWER_DATA["year"] and cat_name == "merchandise" and vm_name in {"fifo", "lifo"} and vm_id in {1, 2}:
                    continue

                # Decide randomly if the row is net or gross (is_net flag)
                is_net = random.choice([0, 1])

                # Choose a pseudo-random amount but ensure positive non-trivial value
                base = 2_000_000 + 100_000 * (yr - 2011)
                amount = _random_amount(base, 0.30)
                rows.append((yr, vm_id, cat_id, is_net, amount))
    return rows

# ---------------------------------------------------------------------------
# Core generator logic
# ---------------------------------------------------------------------------

def create_augmented_db(path: str):
    # Remove any pre-existing file to start fresh
    db_file = Path(path)
    if db_file.exists():
        db_file.unlink()

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Enable foreign keys for data integrity
    cur.execute("PRAGMA foreign_keys = ON;")

    # Create tables
    cur.executescript(
        """
        CREATE TABLE valuation_methods (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE inventory_categories (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE inventory_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            valuation_method_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            is_net INTEGER NOT NULL CHECK (is_net IN (0,1)),
            amount INTEGER NOT NULL,
            FOREIGN KEY (valuation_method_id) REFERENCES valuation_methods(id),
            FOREIGN KEY (category_id)          REFERENCES inventory_categories(id)
        );
        """
    )

    # Populate lookup tables
    cur.executemany(
        "INSERT INTO valuation_methods (id, name, description) VALUES (?, ?, ?);",
        VALUATION_METHODS,
    )

    cur.executemany(
        "INSERT INTO inventory_categories (id, name, description) VALUES (?, ?, ?);",
        INVENTORY_CATEGORIES,
    )

    # Insert answer-critical rows explicitly (is_net = 1)
    cur.executemany(
        """
        INSERT INTO inventory_values (year, valuation_method_id, category_id, is_net, amount)
        VALUES (?,?,?,?,?);
        """,
        [
            (
                ANSWER_DATA["year"],       # 2013
                1,                          # fifo id
                1,                          # merchandise id
                1,                          # is_net
                ANSWER_DATA["fifo_net_merchandise"],
            ),
            (
                ANSWER_DATA["year"],
                2,                          # lifo id
                1,                          # merchandise id
                1,
                ANSWER_DATA["lifo_net_merchandise"],
            ),
        ],
    )

    # Generate and insert decoy rows
    decoys = _generate_decoy_rows()
    cur.executemany(
        """
        INSERT INTO inventory_values (year, valuation_method_id, category_id, is_net, amount)
        VALUES (?,?,?,?,?);
        """,
        decoys,
    )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB with additional indirection & decoy data.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB should be written.")
    args = parser.parse_args()

    create_augmented_db(args.output)
    print(f"Augmented synthetic database successfully written to {args.output}")


if __name__ == "__main__":
    main()
