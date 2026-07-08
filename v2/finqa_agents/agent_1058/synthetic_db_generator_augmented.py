import argparse
import sqlite3
import random
from pathlib import Path

"""
synthetic_db_generator_augmented.py
===================================
Creates a **richer / noisier** SQLite database than the minimal version used
in earlier steps.  The goal is to make agent-reasoning harder while keeping a
clean path to the correct answer.

Schema
------
1. categories
    id              INTEGER PRIMARY KEY
    name            TEXT UNIQUE NOT NULL
    is_enforceable  INTEGER NOT NULL           -- 1 = true contractual obligation

2. obligation_amounts
    category_id     INTEGER NOT NULL           -- FK -> categories.id
    period          TEXT    NOT NULL           -- FY2019 | FY2020_2021 | FY2022_2023 | After_2023
    amount          REAL    NOT NULL           -- stored in millions USD

   PRIMARY KEY (category_id, period)

Populated data
--------------
Enforceable contractual obligation categories (these are required to answer
our question and **mirror the real disclosure figures**):
    • Long-term debt (ex. capital leases)
    • Operating lease obligations
    • Capital lease obligations
    • Purchase obligations & other

Non-enforceable / decoy categories – included to mislead poorly designed
agents:
    • Contingent liabilities
    • Interest expense (future estimate)
    • Environmental reserves

Amounts for decoy categories are synthetic random values so that naïve summing
will produce an incorrect percentage.  Only records flagged `is_enforceable =
1` constitute the denominator and numerator that lead to the correct 40.31 %.
"""

# ----------------------------------------------------------------------------
# Constants – raw numbers taken from the scenario table (in millions USD)
# ----------------------------------------------------------------------------
ENFORCEABLE_DATA = {
    "long_term_debt": {
        "FY2019": 726.6,
        "FY2020_2021": 824.8,
        "FY2022_2023": 1351.0,
        "After_2023": 3136.6,
    },
    "operating_lease_obligations": {
        "FY2019": 132.1,
        "FY2020_2021": 199.9,
        "FY2022_2023": 118.4,
        "After_2023": 165.4,
    },
    "capital_lease_obligations": {
        "FY2019": 5.0,
        "FY2020_2021": 6.7,
        "FY2022_2023": 2.7,
        "After_2023": 138.1,
    },
    "purchase_obligations_and_other": {
        "FY2019": 1676.6,
        "FY2020_2021": 224.1,
        "FY2022_2023": 114.9,
        "After_2023": 194.9,
    },
}

# Synthetic decoy categories – random but reproducible amounts
RNG = random.Random(42)
DECOY_CATEGORY_NAMES = [
    "contingent_liabilities",
    "interest_expense_future",
    "environmental_reserves",
]
PERIODS = ["FY2019", "FY2020_2021", "FY2022_2023", "After_2023"]


# ----------------------------------------------------------------------------
# Helper functions
# ----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT UNIQUE NOT NULL,
            is_enforceable  INTEGER NOT NULL CHECK(is_enforceable IN (0,1))
        );

        CREATE TABLE IF NOT EXISTS obligation_amounts (
            category_id INTEGER NOT NULL,
            period      TEXT    NOT NULL,
            amount      REAL    NOT NULL,
            PRIMARY KEY (category_id, period),
            FOREIGN KEY(category_id) REFERENCES categories(id)
        );
        """
    )
    conn.commit()


def insert_category(cur: sqlite3.Cursor, name: str, is_enforceable: int) -> int:
    cur.execute(
        "INSERT OR IGNORE INTO categories(name, is_enforceable) VALUES (?, ?)",
        (name, is_enforceable),
    )
    cur.execute("SELECT id FROM categories WHERE name = ?", (name,))
    return cur.fetchone()[0]


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert enforceable categories & amounts (true figures from disclosure)
    for cat_name, period_dict in ENFORCEABLE_DATA.items():
        cat_id = insert_category(cur, cat_name, 1)
        for period, amt in period_dict.items():
            cur.execute(
                "INSERT OR REPLACE INTO obligation_amounts(category_id, period, amount) VALUES (?, ?, ?)",
                (cat_id, period, amt),
            )

    # Insert decoy categories with random values
    for cat_name in DECOY_CATEGORY_NAMES:
        cat_id = insert_category(cur, cat_name, 0)
        for period in PERIODS:
            # Random amount between 50 and 1500 (millions) to distort naïve sums
            amt = round(RNG.uniform(50.0, 1500.0), 1)
            cur.execute(
                "INSERT OR REPLACE INTO obligation_amounts(category_id, period, amount) VALUES (?, ?, ?)",
                (cat_id, period, amt),
            )

    conn.commit()


# ----------------------------------------------------------------------------
# Entry point
# ----------------------------------------------------------------------------

def main(db_path: Path):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()
    print(f"Augmented synthetic database written to {db_path.resolve()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    main(Path(args.output))
