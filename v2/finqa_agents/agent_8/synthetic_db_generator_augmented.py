import sqlite3
import os

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script builds a more domain-realistic ***augmented*** SQLite database that
contains the information needed for the task – but in a more normalized and
noisier structure so that an agent must perform several hops to reach the
required data.  The layout deliberately separates *categories*, *years* and
*amount facts* into different tables and adds additional, irrelevant rows to
increase the search space.

Schema (star-schema-like)
------------------------
1. payment_categories
       category_id   INTEGER PRIMARY KEY AUTOINCREMENT
       name          TEXT    UNIQUE NOT NULL
       description   TEXT

2. year_dim
       year_id       INTEGER PRIMARY KEY AUTOINCREMENT
       label         TEXT    UNIQUE NOT NULL   -- e.g. "2011", "thereafter"

3. payment_amounts
       record_id     INTEGER PRIMARY KEY AUTOINCREMENT
       category_id   INTEGER NOT NULL  REFERENCES payment_categories(category_id)
       year_id       INTEGER NOT NULL  REFERENCES year_dim(year_id)
       amount        REAL    NOT NULL
       UNIQUE (category_id, year_id)

Running the script multiple times is idempotent – existing DB file is removed
first.
"""

DB_FILE = "synthetic_finance.db"

###############################################################################
# Source data (core + noise)
###############################################################################

# Core data required to answer the question ----------------------------------
_DEFERRED_PAYMENTS = {
    "2010": 20.5,
    "2011": 34.8,
    "2012": 1.2,
    "2013": 1.1,
    "2014": 2.1,
    "thereafter": 0.3,
}

# Additional categories – mostly noise for the agent -------------------------
_OTHER_CATEGORIES = {
    "redeemable noncontrolling interests and call options with affiliates": {
        "2010": 44.4,
        "2011": 47.9,
        "2012": 40.5,
        "2013": 36.3,
        "2014": 3.3,
        "thereafter": 2.0,
    },
    "total contingent acquisition payments": {
        "2010": 64.9,
        "2011": 82.7,
        "2012": 41.7,
        "2013": 37.4,
        "2014": 5.4,
        "thereafter": 0.3,
    },
    "total": {
        "2010": 63.9,
        "2011": 81.7,
        "2012": 40.7,
        "2013": 36.9,
        "2014": 5.4,
        "thereafter": 0.3,
    },
    # Completely irrelevant business lines
    "marketing expenses": {
        "2010": 150.0,
        "2011": 165.2,
        "2012": 158.7,
        "2013": 170.1,
        "2014": 180.3,
        "thereafter": 99.9,
    },
    "legal reserves": {
        "2010": 12.0,
        "2011": 8.9,
        "2012": 9.1,
        "2013": 11.4,
        "2014": 10.5,
        "thereafter": 7.7,
    },
}

###############################################################################
# Database creation helpers
###############################################################################

def _remove_existing(db_file: str):
    if os.path.exists(db_file):
        os.remove(db_file)


def _populate_dimensions(cur: sqlite3.Cursor, all_year_labels):
    """Insert unique category names and year labels into the dimension tables."""

    # Insert categories
    all_category_names = [
        "deferred acquisition payments",
        *list(_OTHER_CATEGORIES.keys()),
    ]
    cur.executemany(
        "INSERT INTO payment_categories (name, description) VALUES (?, ?)",
        [(name, f"Synthetic description for {name}.") for name in all_category_names],
    )

    # Insert years (string labels – some are non-numeric like "thereafter")
    cur.executemany(
        "INSERT INTO year_dim (label) VALUES (?)",
        [(label,) for label in sorted(all_year_labels, key=str)],
    )


def _get_category_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT category_id FROM payment_categories WHERE name = ?", (name,))
    return cur.fetchone()[0]


def _get_year_id(cur: sqlite3.Cursor, label: str) -> int:
    cur.execute("SELECT year_id FROM year_dim WHERE label = ?", (label,))
    return cur.fetchone()[0]


def _populate_fact_table(cur: sqlite3.Cursor):
    """Insert rows into payment_amounts combining all category/year/amount triples."""

    # Consolidate all data dicts into a single structure
    combined = {
        "deferred acquisition payments": _DEFERRED_PAYMENTS,
        **_OTHER_CATEGORIES,
    }

    for category_name, year_map in combined.items():
        cat_id = _get_category_id(cur, category_name)
        for year_label, amount in year_map.items():
            year_id = _get_year_id(cur, year_label)
            cur.execute(
                "INSERT INTO payment_amounts (category_id, year_id, amount) VALUES (?, ?, ?)",
                (cat_id, year_id, amount),
            )

###############################################################################
# Public entry point
###############################################################################

def create_augmented_database(db_file: str = DB_FILE):
    """Create the augmented database from scratch."""

    _remove_existing(db_file)

    conn = sqlite3.connect(db_file)
    cur = conn.cursor()

    # Create tables ----------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE payment_categories (
            category_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL,
            description  TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE year_dim (
            year_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            label    TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE payment_amounts (
            record_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id  INTEGER NOT NULL,
            year_id      INTEGER NOT NULL,
            amount       REAL    NOT NULL,
            UNIQUE (category_id, year_id),
            FOREIGN KEY (category_id) REFERENCES payment_categories(category_id),
            FOREIGN KEY (year_id)     REFERENCES year_dim(year_id)
        )
        """
    )

    # Populate dimension tables ---------------------------------------------
    all_years = set(_DEFERRED_PAYMENTS.keys())
    for m in _OTHER_CATEGORIES.values():
        all_years.update(m.keys())
    _populate_dimensions(cur, all_years)

    # Populate fact table ----------------------------------------------------
    _populate_fact_table(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    create_augmented_database()
    print(f"Augmented synthetic database created at '{DB_FILE}'.")