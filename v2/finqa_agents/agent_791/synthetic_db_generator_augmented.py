import argparse
import sqlite3
from pathlib import Path
from datetime import date

"""
Augmented Synthetic Database Generator
--------------------------------------
This version creates a richer schema than the minimal variant.  
The goal is to make the retrieval path a little less direct – the core monetary
facts needed to answer the task are now stored in separate dimension / fact
tables together with a variety of distractor data points.

Schema overview
===============
1. item_categories  (dim table)
   id INTEGER PK
   name TEXT UNIQUE

2. accounting_items (dim table)
   id INTEGER PK
   code TEXT UNIQUE            -- machine friendly identifier
   description TEXT            -- human readable
   category_id INTEGER FK -> item_categories.id

3. item_balances (fact table)
   id INTEGER PK
   item_id INTEGER FK -> accounting_items.id
   as_of_date TEXT  (ISO yyyy-mm-dd)
   amount_million REAL         -- monetary figure in millions
   currency TEXT               -- e.g. 'USD', 'EUR'

Only two particular items are necessary for solving the question but we add a
handful of extra ones (unrelated to the question) so that the agent faces a
harder search space.
"""

def create_augmented_db(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Enable foreign key support
        cur.execute("PRAGMA foreign_keys = ON;")

        # --- create tables --------------------------------------------------
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS item_categories (
                id   INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            );

            CREATE TABLE IF NOT EXISTS accounting_items (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                code        TEXT NOT NULL UNIQUE,
                description TEXT NOT NULL,
                category_id INTEGER NOT NULL,
                FOREIGN KEY (category_id) REFERENCES item_categories(id)
            );

            CREATE TABLE IF NOT EXISTS item_balances (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id      INTEGER NOT NULL,
                as_of_date   TEXT NOT NULL,
                amount_million REAL NOT NULL,
                currency     TEXT NOT NULL DEFAULT 'USD',
                FOREIGN KEY (item_id) REFERENCES accounting_items(id)
            );
            """
        )

        # --- clear any existing rows (idempotency) -------------------------
        cur.executescript(
            """
            DELETE FROM item_balances;
            DELETE FROM accounting_items;
            DELETE FROM item_categories;
            """
        )

        # --- populate dimension tables -------------------------------------
        categories = [
            ("tax_liabilities",),
            ("tax_assets",),
            ("goodwill",),
            ("operating_expenses",),
        ]
        cur.executemany("INSERT INTO item_categories (name) VALUES (?)", categories)

        # Helper to fetch category id by name
        cur.execute("SELECT id, name FROM item_categories")
        cat_lookup = {name: cid for cid, name in cur.fetchall()}

        items = [
            # Core items needed for the answer
            (
                "unrecognized_tax_benefits_total",
                "Total unrecognized tax benefits",
                cat_lookup["tax_liabilities"],
            ),
            (
                "interest_penalties_unrecognized_tax",
                "Interest & penalties liability related to unrecognized tax benefits",
                cat_lookup["tax_liabilities"],
            ),
            # Some distractor items
            (
                "deferred_tax_assets",
                "Deferred tax assets – various jurisdictions",
                cat_lookup["tax_assets"],
            ),
            (
                "goodwill_carrying_value",
                "Carrying value of goodwill",
                cat_lookup["goodwill"],
            ),
            (
                "sg_and_a_expenses",
                "Selling, General & Administrative expenses",
                cat_lookup["operating_expenses"],
            ),
        ]
        cur.executemany(
            "INSERT INTO accounting_items (code, description, category_id) VALUES (?, ?, ?)",
            items,
        )

        # Build item id lookup
        cur.execute("SELECT id, code FROM accounting_items")
        item_lookup = {code: iid for iid, code in cur.fetchall()}

        # --- populate fact table ------------------------------------------
        balances = [
            # Primary facts for the task (as of 2007-12-31)
            (item_lookup["unrecognized_tax_benefits_total"], "2007-12-31", 200.0, "USD"),
            (item_lookup["interest_penalties_unrecognized_tax"], "2007-12-31", 36.0, "USD"),
            # Same items on other dates (noise)
            (item_lookup["unrecognized_tax_benefits_total"], "2006-12-31", 185.0, "USD"),
            (item_lookup["interest_penalties_unrecognized_tax"], "2006-12-31", 30.0, "USD"),
            # Distractor items balances (various dates)
            (item_lookup["deferred_tax_assets"], "2007-12-31", 420.0, "USD"),
            (item_lookup["goodwill_carrying_value"], "2007-12-31", 1500.0, "USD"),
            (item_lookup["sg_and_a_expenses"], "2007-12-31", 890.0, "USD"),
            (item_lookup["deferred_tax_assets"], "2006-12-31", 390.0, "USD"),
        ]

        cur.executemany(
            """
            INSERT INTO item_balances (item_id, as_of_date, amount_million, currency)
            VALUES (?, ?, ?, ?)
            """,
            balances,
        )

        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite DB file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_db(Path(args.output))


if __name__ == "__main__":
    main()
