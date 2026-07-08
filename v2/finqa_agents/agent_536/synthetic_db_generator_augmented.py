import argparse
import sqlite3
import random
from typing import List, Tuple

# -------------------------------
# Helper functions
# -------------------------------

def create_tables(conn: sqlite3.Connection) -> None:
    """Create a more elaborate schema that models year‐over‐year movements of unrecognised tax benefits."""
    cur = conn.cursor()

    # Table cataloguing the different kinds of movements / balances that can appear in the roll-forward
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS Category (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT UNIQUE NOT NULL
        );
        """
    )

    # Table holding the actual numeric amounts (in millions)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS Movement (
            year INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES Category(id)
        );
        """
    )

    # Optional helper – meta information that is *not* required for the answer but adds noise
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS YearMeta (
            year INTEGER PRIMARY KEY,
            commentary TEXT
        );
        """
    )
    conn.commit()


def seed_categories(cur: sqlite3.Cursor) -> List[Tuple[int, str]]:
    """Insert all possible categories and return a list of (id, description)."""
    descriptions = [
        "balance at january 1",
        "additions for current year tax positions",
        "additions for tax positions of prior years",
        "reductions for tax positions of prior years",
        "settlements",
        "lapse of statute of limitations",
        "balance at december 31",
    ]

    cur.executemany(
        "INSERT OR IGNORE INTO Category (description) VALUES (?)",
        [(d,) for d in descriptions],
    )
    # Fetch the mapping back
    cur.execute("SELECT id, description FROM Category")
    return cur.fetchall()


def seed_movements(cur: sqlite3.Cursor, cat_map: dict):
    """Populate Movement table with both relevant and distracting data."""
    # Canonical numbers required for the answer
    data_required = [
        (2016, "balance at december 31", 352),
        (2017, "balance at december 31", 348),
        (2018, "balance at december 31", 463),
    ]

    # Insert required data
    cur.executemany(
        "INSERT INTO Movement (year, category_id, amount) VALUES (?, ?, ?)",
        [
            (year, cat_map[desc], amt)
            for year, desc, amt in data_required
        ],
    )

    # Add extra, irrelevant rows to increase search space
    random.seed(42)
    additional_years = [2014, 2015, 2019]
    other_categories = [
        "balance at january 1",
        "additions for current year tax positions",
        "additions for tax positions of prior years",
        "reductions for tax positions of prior years",
        "settlements",
        "lapse of statute of limitations",
    ]

    extra_rows = []
    for year in additional_years:
        for desc in other_categories + ["balance at december 31"]:
            # Generate semi-random, yet plausible magnitudes
            amount = random.randint(50, 800)
            extra_rows.append((year, cat_map[desc], amount))

    # Also sprinkle extra categories for existing years (2016-2018) to distract further
    for year in [2016, 2017, 2018]:
        for desc in other_categories:
            amount = random.randint(1, 500)
            extra_rows.append((year, cat_map[desc], amount))

    cur.executemany(
        "INSERT INTO Movement (year, category_id, amount) VALUES (?, ?, ?)",
        extra_rows,
    )


def seed_year_meta(cur: sqlite3.Cursor):
    """Insert innocuous commentary for each year (pure noise)."""
    texts = {
        2014: "Pre-Brazil divestiture period.",
        2015: "Significant regulatory changes announced.",
        2016: "Strategic review initiated.",
        2017: "De-consolidation of Eletropaulo completed.",
        2018: "Full exit from Brazilian distribution market.",
        2019: "Base-line year post restructuring.",
    }
    cur.executemany(
        "INSERT OR IGNORE INTO YearMeta (year, commentary) VALUES (?, ?)",
        list(texts.items()),
    )


def seed_data(conn: sqlite3.Connection):
    """Seed all tables with synthetic yet coherent data."""
    cur = conn.cursor()

    # 1. Categories
    cat_rows = seed_categories(cur)
    cat_map = {desc: cid for cid, desc in cat_rows}

    # 2. Movements
    seed_movements(cur, cat_map)

    # 3. Year meta / noise
    seed_year_meta(cur)

    conn.commit()


# -------------------------------
# Main entry point
# -------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite DB with additional tables / rows to increase reasoning complexity."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_tables(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()