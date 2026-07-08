import argparse
import os
import random
import sqlite3
from datetime import datetime

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a *richer* SQLite database for the augmented environment.  The goal is
not only to contain the information necessary to answer the target question
but also to include plenty of additional / distracting data that forces an
agent to plan several hops before it can obtain the desired amount.

Schema (3-NF style)
===================
1. fiscal_years
   • year_id  INTEGER PRIMARY KEY
   • year     INTEGER UNIQUE            -- e.g. 2012, 2013

2. balance_sheet_items
   • item_id  INTEGER PRIMARY KEY
   • name     TEXT    UNIQUE            -- snake_cased name of the line item

3. balance_sheet_values
   • year_id  INTEGER  REFERENCES fiscal_years(year_id)
   • item_id  INTEGER  REFERENCES balance_sheet_items(item_id)
   • amount   REAL     NOT NULL         -- stored in *millions* USD
   • PRIMARY KEY (year_id, item_id)

The database additionally contains many irrelevant rows (extra items / years)
to increase the search space.
"""

# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------

def _create_connection(db_path: str) -> sqlite3.Connection:
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    return sqlite3.connect(db_path)


def _init_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        DROP TABLE IF EXISTS balance_sheet_values;
        DROP TABLE IF EXISTS fiscal_years;
        DROP TABLE IF EXISTS balance_sheet_items;

        CREATE TABLE fiscal_years (
            year_id INTEGER PRIMARY KEY,
            year     INTEGER UNIQUE
        );

        CREATE TABLE balance_sheet_items (
            item_id INTEGER PRIMARY KEY,
            name    TEXT UNIQUE
        );

        CREATE TABLE balance_sheet_values (
            year_id INTEGER,
            item_id INTEGER,
            amount  REAL NOT NULL,
            PRIMARY KEY (year_id, item_id),
            FOREIGN KEY (year_id)  REFERENCES fiscal_years(year_id),
            FOREIGN KEY (item_id)  REFERENCES balance_sheet_items(item_id)
        );
        """
    )
    conn.commit()


def _populate_static_domains(conn: sqlite3.Connection):
    """Insert years 2011-2015 and a set of balance-sheet items."""
    years = list(range(2011, 2016))  # 2011-2015 inclusive
    items = [
        "cash_cash_equivalents_and_marketable_securities",
        "short_term_borrowings",
        "current_portion_long_term_debt",
        "long_term_debt",
        "total_debt",
        "accounts_receivable",
        "inventory",
        "goodwill",
        "intangible_assets",
    ]

    conn.executemany("INSERT INTO fiscal_years(year) VALUES (?);", [(y,) for y in years])
    conn.executemany(
        "INSERT INTO balance_sheet_items(name) VALUES (?);", [(n,) for n in items]
    )
    conn.commit()


# Known factual amounts for the target item (question critical)
_TRUE_CASH_BALANCES = {
    2012: 2590.8,
    2013: 1642.1,
}


def _random_amount() -> float:
    """Generate a random but plausible financial amount in millions."""
    return round(random.uniform(50.0, 4000.0), 1)


def _populate_values(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Fetch domain ids
    year_rows = {year: year_id for year_id, year in cur.execute("SELECT year_id, year FROM fiscal_years;")}
    item_rows = {name: item_id for item_id, name in cur.execute("SELECT item_id, name FROM balance_sheet_items;")}

    # 1) Insert the *true* rows required for the answer
    cash_item_id = item_rows["cash_cash_equivalents_and_marketable_securities"]
    data_true = [
        (year_rows[yr], cash_item_id, amt) for yr, amt in _TRUE_CASH_BALANCES.items()
    ]
    cur.executemany(
        "INSERT INTO balance_sheet_values(year_id, item_id, amount) VALUES (?, ?, ?);",
        data_true,
    )

    # 2) Fill the rest of the grid with random / irrelevant data
    for year, year_id in year_rows.items():
        for item, item_id in item_rows.items():
            # skip true rows already inserted
            if (year in _TRUE_CASH_BALANCES) and (
                item == "cash_cash_equivalents_and_marketable_securities"
            ):
                continue
            amount = _random_amount()
            cur.execute(
                "INSERT OR IGNORE INTO balance_sheet_values(year_id, item_id, amount) VALUES (?, ?, ?);",
                (year_id, item_id, amount),
            )

    conn.commit()


# ----------------------------------------------------------------------------
# main entry-point
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite DB file that will be produced.",
    )
    args = parser.parse_args()

    random.seed(datetime.utcnow().timestamp())

    conn = _create_connection(args.output)
    try:
        _init_schema(conn)
        _populate_static_domains(conn)
        _populate_values(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
