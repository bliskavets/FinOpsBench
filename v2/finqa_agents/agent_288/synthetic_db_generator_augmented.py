import argparse
import os
import random
import sqlite3
from datetime import datetime

"""
synthetic_db_generator_augmented.py
===================================
This generator builds an **augmented** SQLite database that is intentionally
more complex than the minimal version created earlier.  The schema introduces
additional tables, relationships and a variety of distracting records so that
an agent has to perform a multi-hop reasoning chain to uncover the two numbers
needed to answer the question:
    "What portion of the total purchase consideration was issued at the time of the true-up?"

Schema overview
---------------
1.  categories
        id              INTEGER  PK
        category_name   TEXT     UNIQUE NOT NULL

2.  financial_items
        id              INTEGER  PK
        item_name       TEXT     UNIQUE NOT NULL
        amount_millions REAL     NOT NULL
        category_id     INTEGER  FK → categories(id)
        created_at      TEXT     ISO timestamp (noise – not used)

3.  item_aliases         -- provides alternate spellings / shortcuts that the
                            agent may want to search through.
        id          INTEGER  PK
        item_id     INTEGER  FK → financial_items(id)
        alias       TEXT     NOT NULL

4.  accounting_notes     -- *irrelevant* narrative data to increase DB size.
        id          INTEGER PK
        note        TEXT
        category_id INTEGER  FK → categories(id)

Only two *critical* rows inside financial_items matter for the answer:
   • "Visa Inc. shares issued as additional purchase consideration at the time of the true-up" (numerator)
   • "Total purchase consideration" (denominator)
All other rows are decoys.
"""

#############################################
# DATA HELPERS
#############################################

decoy_purchase_items = [
    ("True-up adjustment reserve", 250),
    ("Pre-true-up contingency shares", 80),
    ("Post-closing purchase consideration accrual", 150),
    ("Total purchase consideration expected", 19000),
]

decoy_operating_expenses = [
    ("Marketing expense", 1250),
    ("Research and development", 640),
    ("General & administrative", 820),
]

decoy_revenues = [
    ("Net service revenues", 4700),
    ("Net data processing revenues", 3100),
]

random_notes = [
    "Management believes these amounts are adequate to cover potential exposures.",
    "The increase was primarily driven by higher client incentives.",
    "Amounts include inter-segment eliminations.",
]


def build_database(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign keys
    cur.execute("PRAGMA foreign_keys = ON;")

    ##############################
    # Create tables
    ##############################
    cur.executescript(
        """
        CREATE TABLE categories (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE financial_items (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name       TEXT UNIQUE NOT NULL,
            amount_millions REAL NOT NULL,
            category_id     INTEGER NOT NULL,
            created_at      TEXT NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );

        CREATE TABLE item_aliases (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER NOT NULL,
            alias   TEXT NOT NULL,
            FOREIGN KEY (item_id) REFERENCES financial_items(id)
        );

        CREATE TABLE accounting_notes (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            note        TEXT NOT NULL,
            category_id INTEGER,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );
        """
    )

    ##############################
    # Populate categories
    ##############################
    categories = [
        "Purchase Consideration",
        "Operating Expense",
        "Revenue",
        "Liability",
        "Equity",
    ]
    cur.executemany("INSERT INTO categories (category_name) VALUES (?);", [(c,) for c in categories])
    conn.commit()

    # Helper to fetch category id quickly
    def cat_id(name):
        row = cur.execute("SELECT id FROM categories WHERE category_name = ?;", (name,)).fetchone()
        return row[0]

    now = datetime.utcnow().isoformat()

    ########################################
    # Insert *critical* purchase consideration rows
    ########################################
    purchase_rows = [
        (
            "Visa Inc. shares issued as additional purchase consideration at the time of the true-up",
            1150,
        ),
        ("Total purchase consideration", 18413),
    ] + decoy_purchase_items

    for name, amount in purchase_rows:
        cur.execute(
            "INSERT INTO financial_items (item_name, amount_millions, category_id, created_at) VALUES (?,?,?,?);",
            (name, amount, cat_id("Purchase Consideration"), now),
        )

    ########################################
    # Insert operating expenses & revenues (noise)
    ########################################
    for name, amt in decoy_operating_expenses:
        cur.execute(
            "INSERT INTO financial_items (item_name, amount_millions, category_id, created_at) VALUES (?,?,?,?);",
            (name, amt, cat_id("Operating Expense"), now),
        )

    for name, amt in decoy_revenues:
        cur.execute(
            "INSERT INTO financial_items (item_name, amount_millions, category_id, created_at) VALUES (?,?,?,?);",
            (name, amt, cat_id("Revenue"), now),
        )

    ########################################
    # Insert aliases for search flexibility
    ########################################
    # Map of canonical name → aliases list
    alias_map = {
        "Visa Inc. shares issued as additional purchase consideration at the time of the true-up": [
            "true-up shares issued",
            "additional purchase true-up",
            "shares issued true-up",
        ],
        "Total purchase consideration": [
            "aggregate purchase consideration",
            "overall purchase consideration",
            "purchase consideration total",
        ],
    }

    for canonical, aliases in alias_map.items():
        item_row = cur.execute(
            "SELECT id FROM financial_items WHERE item_name = ?;", (canonical,)
        ).fetchone()
        if item_row:
            item_id = item_row[0]
            cur.executemany(
                "INSERT INTO item_aliases (item_id, alias) VALUES (?,?);",
                [(item_id, a) for a in aliases],
            )

    ########################################
    # Insert noisy accounting notes
    ########################################
    for note in random_notes:
        cur.execute(
            "INSERT INTO accounting_notes (note, category_id) VALUES (?, ?);",
            (note, random.choice([cat_id("Operating Expense"), cat_id("Revenue")]),),
        )

    conn.commit()
    conn.close()


#############################################
# CLI ENTRY POINT
#############################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic_finance.db with a complex schema"
    )
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path to output SQLite DB"
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database generated at {args.output}")


if __name__ == "__main__":
    main()
