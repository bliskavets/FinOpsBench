import argparse
import random
import sqlite3
from pathlib import Path

"""synthetic_db_generator_augmented.py
Creates a richer / noisier SQLite database for the credit-commitment scenario.
Compared to the simple version, data are split into several related tables and
stored in different units (millions instead of billions) to add indirection for
an LLM-agent.  Additional irrelevant rows are inserted so that the answer is
still *reachable* but hidden in a bigger haystack.

Schema (all amounts expressed in *millions*):

1. years (year INTEGER PRIMARY KEY)
2. commitment_categories (id INTEGER PK, name TEXT UNIQUE)
3. commitment_amounts (
       year INTEGER  → years.year,
       category_id   → commitment_categories.id,
       amount_type   TEXT CHECK(amount_type IN ('gross','participations','net')),
       amount_value  REAL,     --   value in **millions**
       unit          TEXT,     --   currently always 'millions'
       PRIMARY KEY (year, category_id, amount_type)
   )

Only the rows for amount_type = 'net' and category = 'Commercial' for 2007 &
2006 are required to compute the answer – they are inserted with the true
values 8.9 B and 8.3 B i.e. 8 900 M and 8 300 M respectively.  A good number of
irrelevant rows are filled with random(ish) data to mislead naïve agents.
"""

###############################################################################
# Helper functions                                                            #
###############################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS years (
            year INTEGER PRIMARY KEY
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS commitment_categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS commitment_amounts (
            year         INTEGER NOT NULL,
            category_id  INTEGER NOT NULL,
            amount_type  TEXT    NOT NULL CHECK(amount_type IN ('gross','participations','net')),
            amount_value REAL    NOT NULL,      -- stored in millions
            unit         TEXT    NOT NULL DEFAULT 'millions',
            PRIMARY KEY (year, category_id, amount_type),
            FOREIGN KEY (year)        REFERENCES years(year),
            FOREIGN KEY (category_id) REFERENCES commitment_categories(id)
        );
        """
    )
    conn.commit()


def populate_reference_tables(conn: sqlite3.Connection):
    """Insert years 2005-2009 and four high-level categories."""
    cur = conn.cursor()
    years = [(y,) for y in range(2005, 2010)]
    cur.executemany("INSERT OR IGNORE INTO years(year) VALUES (?)", years)

    categories = [
        ("Commercial",),
        ("Consumer",),
        ("Commercial Real Estate",),
        ("Other",),
    ]
    cur.executemany("INSERT OR IGNORE INTO commitment_categories(name) VALUES (?)", categories)
    conn.commit()


def _cat_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM commitment_categories WHERE name = ?", (name,))
    row = cur.fetchone()
    if not row:
        raise ValueError(f"Category '{name}' missing while populating database.")
    return int(row[0])


def populate_amounts(conn: sqlite3.Connection):
    """Insert both relevant and noisy data into commitment_amounts."""
    cur = conn.cursor()

    # Helper list of amount_types; for irrelevant years we will insert all 3.
    amount_types = ["gross", "participations", "net"]

    # ---- 1. Insert THE relevant rows ----
    comm_id = _cat_id(conn, "Commercial")
    relevant_rows = [
        (2007, comm_id, "net", 8900.0, "millions"),  # 8.9 billion
        (2006, comm_id, "net", 8300.0, "millions"),  # 8.3 billion
    ]
    cur.executemany(
        """
        INSERT OR REPLACE INTO commitment_amounts (
            year, category_id, amount_type, amount_value, unit)
        VALUES (?, ?, ?, ?, ?)
        """,
        relevant_rows,
    )

    # ---- 2. Insert a lot of irrelevant noise ----
    category_ids = {
        name: _cat_id(conn, name)
        for name in ("Commercial", "Consumer", "Commercial Real Estate", "Other")
    }

    random.seed(42)
    noise_rows = []
    for year in range(2005, 2010):
        for cat, c_id in category_ids.items():
            for a_type in amount_types:
                # Skip the two rows we already inserted exactly (net 2006 & 2007 Commercial)
                if (year, c_id, a_type) in {
                    (2007, comm_id, "net"),
                    (2006, comm_id, "net"),
                }:
                    continue
                # Generate a pseudo-random amount between 1 000 and 50 000 millions
                amount = round(random.uniform(1000.0, 50000.0), 1)
                noise_rows.append((year, c_id, a_type, amount, "millions"))

    cur.executemany(
        """
        INSERT OR REPLACE INTO commitment_amounts (
            year, category_id, amount_type, amount_value, unit)
        VALUES (?, ?, ?, ?, ?)
        """,
        noise_rows,
    )
    conn.commit()

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate complex synthetic finance DB (augmented version).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to SQLite database (will be overwritten if exists).",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_reference_tables(conn)
        populate_amounts(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
