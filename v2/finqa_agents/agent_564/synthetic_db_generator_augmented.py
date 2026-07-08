import argparse
import random
import sqlite3
from pathlib import Path

"""synthetic_db_generator_augmented.py

Augmented version of the synthetic database generator.  We intentionally
re-structure the schema so that the key information the agent needs
(interest & penalties *accrued* balances for two separate fiscal years)
now lives a couple of relational hops away.  Additional tables and rows
are introduced as distractors so that naïve agents (or poorly designed
plans) can easily fetch irrelevant numbers.

Schema (v2)
===========
1. fiscal_years
   id  INTEGER   PK
   year INTEGER  Unique, e.g. 2014, 2015 …

2. categories
   id   INTEGER  PK
   code TEXT     Unique slug such as "interest_and_penalties".
   label TEXT    Human-readable description.

3. accruals
   id           INTEGER PK
   fy_id        INTEGER → fiscal_years.id
   category_id  INTEGER → categories.id
   amount       REAL
   units        TEXT    e.g. "USDm"  (all numbers are millions of USD)

4. adjustments   ← PURE DISTRACTOR
   id           INTEGER PK
   fy_id        INTEGER → fiscal_years.id
   category_id  INTEGER → categories.id
   adj_type     TEXT    ('reclass', 'fx', …)
   adj_amount   REAL

Only (categories, fiscal_years, accruals) are necessary to solve the
question.  The *adjustments* table plus extra categories/years make the
dataset noisier.
"""

# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------

CATEGORY_DEFS = [
    ("interest_and_penalties", "Accrued balance for interest & penalties"),
    ("interest_and_penalties_expense", "Current-period interest & penalty expense"),
    ("unrecognized_tax_benefits", "Unrecognized tax benefit liability"),
    ("valuation_allowance", "Deferred tax asset valuation allowance"),
]

YEARS = [2013, 2014, 2015, 2016, 2017]  # include extra years as noise

# Hard-coded ground-truth values for the task
TRUE_BALANCES = {
    2015: 7.5,
    2016: 9.8,
}

# ----------------------------------------------------------------------------
# Schema creation & population
# ----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute("DROP TABLE IF EXISTS adjustments")
    cur.execute("DROP TABLE IF EXISTS accruals")
    cur.execute("DROP TABLE IF EXISTS categories")
    cur.execute("DROP TABLE IF EXISTS fiscal_years")

    cur.execute(
        """
        CREATE TABLE fiscal_years (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            year  INTEGER NOT NULL UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE categories (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            code  TEXT    NOT NULL UNIQUE,
            label TEXT    NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE accruals (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            fy_id       INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount      REAL    NOT NULL,
            units       TEXT    DEFAULT 'USDm',
            FOREIGN KEY (fy_id)       REFERENCES fiscal_years(id),
            FOREIGN KEY (category_id) REFERENCES categories(id)
        )
        """
    )

    # Pure distractor – not required to answer the question
    cur.execute(
        """
        CREATE TABLE adjustments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            fy_id       INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            adj_type    TEXT    NOT NULL,
            adj_amount  REAL    NOT NULL,
            FOREIGN KEY (fy_id)       REFERENCES fiscal_years(id),
            FOREIGN KEY (category_id) REFERENCES categories(id)
        )
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Insert fiscal years & keep an id ↔ year map
    year_to_id = {}
    for yr in YEARS:
        cur.execute("INSERT INTO fiscal_years (year) VALUES (?)", (yr,))
        year_to_id[yr] = cur.lastrowid

    # Insert categories & keep code ↔ id mapping
    cat_to_id = {}
    for code, label in CATEGORY_DEFS:
        cur.execute("INSERT INTO categories (code, label) VALUES (?, ?)", (code, label))
        cat_to_id[code] = cur.lastrowid

    # Populate accruals:  – core rows for our task
    for yr, amount in TRUE_BALANCES.items():
        cur.execute(
            "INSERT INTO accruals (fy_id, category_id, amount) VALUES (?, ?, ?)",
            (year_to_id[yr], cat_to_id["interest_and_penalties"], amount),
        )

    # Add noise: random accruals for other categories / years
    random.seed(42)
    for code in cat_to_id.keys():
        for yr in YEARS:
            if code == "interest_and_penalties" and yr in TRUE_BALANCES:
                # Skip – already inserted exact task rows
                continue
            amt = round(random.uniform(3.0, 20.0), 1)
            cur.execute(
                "INSERT INTO accruals (fy_id, category_id, amount) VALUES (?, ?, ?)",
                (year_to_id[yr], cat_to_id[code], amt),
            )

    # Populate adjustments table as further distractor
    adj_types = ["reclass", "fx", "correction"]
    for _ in range(150):
        fy_id = random.choice(list(year_to_id.values()))
        cat_id = random.choice(list(cat_to_id.values()))
        adj_type = random.choice(adj_types)
        adj_amount = round(random.uniform(-5.0, 5.0), 2)
        cur.execute(
            "INSERT INTO adjustments (fy_id, category_id, adj_type, adj_amount) VALUES (?, ?, ?, ?)",
            (fy_id, cat_id, adj_type, adj_amount),
        )

    conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite DB path to write (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Make sure parent directories exist
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
