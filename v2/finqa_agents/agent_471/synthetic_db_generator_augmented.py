import argparse
import sqlite3
from pathlib import Path

"""Synthetic DB generator (augmented version)
Creates a richer SQLite schema that still contains the information required to
compute the 2013 Level-3 total-derivative net change, but scatters the data
across multiple tables and introduces extra, distracting data.

Schema
------
1. categories
   id           INTEGER  PK
   name         TEXT     unique name of the derivative category
   grouping     TEXT     logical grouping (e.g., 'derivative_component', 'other')

2. yearly_balances
   id                INTEGER PK
   category_id       INTEGER FK->categories(id)
   year              INTEGER  reporting year
   beginning_mil     REAL     beginning-of-year balance (millions)
   ending_mil        REAL     end-of-year balance (millions)
   FOREIGN KEY(category_id) REFERENCES categories(id)

The row for the aggregate "total derivatives" is intentionally omitted so that
it must be derived by summing component categories.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_tables(conn: sqlite3.Connection):
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;
        
        CREATE TABLE IF NOT EXISTS categories (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT UNIQUE NOT NULL,
            grouping TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS yearly_balances (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id    INTEGER NOT NULL,
            year           INTEGER NOT NULL,
            beginning_mil  REAL NOT NULL,
            ending_mil     REAL NOT NULL,
            FOREIGN KEY(category_id) REFERENCES categories(id)
        );
        """
    )
    conn.commit()


def insert_category(conn: sqlite3.Connection, name: str, grouping: str) -> int:
    cur = conn.execute(
        "INSERT OR IGNORE INTO categories (name, grouping) VALUES (?, ?);", (name, grouping)
    )
    # fetch id (new or existing)
    cur = conn.execute("SELECT id FROM categories WHERE name = ?;", (name,))
    return cur.fetchone()[0]


def populate_data(conn: sqlite3.Connection):
    # Relevant derivative Level-3 component categories
    components = {
        "interest_rates": (-355, -86),
        "credit": (6228, 4176),
        "currencies": (35, -200),
        "commodities": (-304, 60),
        "equities": (-1248, -959),
    }

    # Distractor categories that are NOT part of Level-3 total derivatives net number
    distractors = {
        "mortgages": (500, 725),
        "structured_products": (-880, -910),
        "fx_options": (120, 133),
    }

    # Insert components
    for cat, (beg, end) in components.items():
        c_id = insert_category(conn, cat, "derivative_component")
        conn.execute(
            """
            INSERT INTO yearly_balances (category_id, year, beginning_mil, ending_mil)
            VALUES (?, 2013, ?, ?)
            """,
            (c_id, beg, end),
        )

    # Insert distractor rows for 2013
    for cat, (beg, end) in distractors.items():
        c_id = insert_category(conn, cat, "other")
        conn.execute(
            """
            INSERT INTO yearly_balances (category_id, year, beginning_mil, ending_mil)
            VALUES (?, 2013, ?, ?)
            """,
            (c_id, beg, end),
        )

    # Add multiple years worth of data (noise) for every category
    for year in (2012, 2014):
        for cat_id, cat_name, grp in conn.execute("SELECT id, name, grouping FROM categories;").fetchall():
            # fabricate some pseudo-random balances just for noise
            beg = (hash(cat_name + str(year)) % 5000) - 2500  # range (~-2500, 2500)
            end = beg + (hash("end" + cat_name + str(year)) % 800) - 400  # plus/minus 400
            conn.execute(
                """
                INSERT INTO yearly_balances (category_id, year, beginning_mil, ending_mil)
                VALUES (?, ?, ?, ?);
                """,
                (cat_id, year, beg, end),
            )

    conn.commit()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        create_tables(conn)
        populate_data(conn)
        print(f"Augmented synthetic DB created at {db_path}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
