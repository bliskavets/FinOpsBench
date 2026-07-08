"""synthetic_db_generator_augmented.py

Augmented version of the synthetic finance-disclosure database.  Compared to
`synthetic_db_generator.py`, this script introduces a more realistic and
therefore noisier relational schema.  The answer to the original question
("What was the percentage increase in the operating lease obligations from
2009 to 2010?") is still present but is now buried in a set of interconnected
entities and surrounded by additional – distracting – information.

Schema overview (primary keys underlined):

    obligation_categories
        ├─ category_id   INTEGER  PRIMARY KEY
        └─ name          TEXT     UNIQUE NOT NULL

    fiscal_years
        ├─ year_id       INTEGER  PRIMARY KEY
        ├─ year          INTEGER  UNIQUE NOT NULL   -- e.g. 2009
        └─ description   TEXT

    contractual_obligations
        ├─ obligation_id INTEGER  PRIMARY KEY
        ├─ year_id       INTEGER  NOT NULL  -- FK → fiscal_years.year_id
        ├─ category_id   INTEGER  NOT NULL  -- FK → obligation_categories.category_id
        ├─ amount_million REAL    NOT NULL  -- expressed in millions USD
        └─ currency      TEXT     NOT NULL  -- for realism; always "USD" here

A few additional *distractor* categories and fiscal years are inserted so that
an agent has to identify the correct rows instead of trivially reading the
only records that exist.

Run the script with the CLI argument ``--output`` to specify where the SQLite
file should be written (defaults to ``synthetic_finance.db``).
"""

from __future__ import annotations

import argparse
import os
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

DEFAULT_DB_PATH = "synthetic_finance.db"

###############################################################################
# Helper functions                                                            #
###############################################################################

def create_connection(db_path: str) -> sqlite3.Connection:
    """Create a SQLite connection and make sure parent dirs exist."""
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(db_path)


def create_schema(conn: sqlite3.Connection) -> None:
    """Create all tables for the augmented database."""
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligation_categories (
            category_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_years (
            year_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER UNIQUE NOT NULL,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS contractual_obligations (
            obligation_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id         INTEGER NOT NULL,
            category_id     INTEGER NOT NULL,
            amount_million  REAL    NOT NULL,
            currency        TEXT    NOT NULL DEFAULT 'USD',
            FOREIGN KEY (year_id)    REFERENCES fiscal_years(year_id),
            FOREIGN KEY (category_id)REFERENCES obligation_categories(category_id)
        );
        """
    )

    conn.commit()


def seed_categories(conn: sqlite3.Connection) -> List[Tuple[int, str]]:
    """Insert a fixed set of obligation categories and return [(id, name), …]."""
    categories = [
        "long-term debt obligations",
        "operating lease obligations",  # <-- the category relevant to the answer
        "purchase obligations",
        "other liabilities",
        "irrelevant marketing spend",   # distractor
        "future tech investments"       # distractor
    ]

    cur = conn.cursor()
    for name in categories:
        cur.execute(
            "INSERT OR IGNORE INTO obligation_categories(name) VALUES (?);", (name,)
        )
    conn.commit()

    cur.execute("SELECT category_id, name FROM obligation_categories;")
    return cur.fetchall()


def seed_years(conn: sqlite3.Connection) -> List[Tuple[int, int]]:
    """Insert fiscal years 2008-2013 plus some earlier/ later distractors."""
    years = list(range(2006, 2016))  # 2006-2015 inclusive

    cur = conn.cursor()
    for yr in years:
        descr = f"Citigroup fiscal year {yr}"
        cur.execute(
            "INSERT OR IGNORE INTO fiscal_years(year, description) VALUES (?, ?);",
            (yr, descr),
        )
    conn.commit()

    cur.execute("SELECT year_id, year FROM fiscal_years;")
    return cur.fetchall()


def seed_obligations(conn: sqlite3.Connection, categories: List[Tuple[int, str]], years: List[Tuple[int, int]]) -> None:
    """Populate the contractual_obligations table with both relevant and noisy data."""
    # Helper dicts for easy lookup
    cat_name_to_id = {name: cid for cid, name in categories}
    year_to_id = {yr: yid for yid, yr in years}

    obligations_rows = []  # (year_id, category_id, amount_million, currency)

    # Insert the TRUE data points for the target question.
    obligations_rows.append(
        (year_to_id[2009], cat_name_to_id["operating lease obligations"], 1328, "USD")
    )
    obligations_rows.append(
        (year_to_id[2010], cat_name_to_id["operating lease obligations"], 1470, "USD")
    )

    # Insert additional genuine (but irrelevant for the final answer) data
    additional_values = {
        "long-term debt obligations": {
            2009: 88472,
            2010: 41431,
            2011: 42112,
            2012: 27999,
        },
        "purchase obligations": {
            2009: 2214,
            2010: 750,
            2011: 700,
            2012: 444,
        },
        "other liabilities": {
            2009: 38221,
            2010: 792,
        },
    }

    for cat_name, yearly_values in additional_values.items():
        for yr, amount in yearly_values.items():
            obligations_rows.append(
                (year_to_id[yr], cat_name_to_id[cat_name], amount, "USD")
            )

    # Add *distractor* rows with random numbers for all other combinations
    random.seed(42)
    distractor_categories = [
        "irrelevant marketing spend",
        "future tech investments",
    ]
    for cat_name in distractor_categories:
        cat_id = cat_name_to_id[cat_name]
        for yr in range(2006, 2016):
            amount = round(random.uniform(50, 5000), 2)
            obligations_rows.append((year_to_id[yr], cat_id, amount, "USD"))

    # Bulk insert
    conn.executemany(
        """
        INSERT INTO contractual_obligations (year_id, category_id, amount_million, currency)
        VALUES (?, ?, ?, ?);
        """,
        obligations_rows,
    )
    conn.commit()


###############################################################################
# Main entry-point                                                            #
###############################################################################

def main(db_path: str) -> None:
    """Create the augmented SQLite database and populate it with seed data."""
    if os.path.exists(db_path):
        os.remove(db_path)  # Start fresh each time for reproducibility

    with create_connection(db_path) as conn:
        create_schema(conn)
        categories = seed_categories(conn)
        years = seed_years(conn)
        seed_obligations(conn, categories, years)

    abs_path = os.path.abspath(db_path)
    print(f"Augmented synthetic finance database created at: {abs_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    main(args.output)
