import argparse
import random
import sqlite3
from pathlib import Path

"""
This augmented DB generator deliberately introduces a more relational structure and
additional (distracting) data to increase the reasoning depth required from an
agent.  
The schema now uses separate dimension tables (categories, fiscal_years) and a
fact table (earnings_amounts). Extra categories and years are inserted so that
the agent must explicitly choose the correct category id for the correct year.  
The essential data needed to answer the question (interest_income and total for
2010) are still present and unchanged (34 and 214, respectively).
"""

###############################################################################
# Schema helpers
###############################################################################

CATEGORY_ROWS = [
    # core categories needed for the answer
    ("interest_income", "Interest earned on cash & equivalents"),
    ("royalty_income", "Income from royalties"),
    ("share_of_net_earnings", "Equity affiliates earnings / loss"),
    ("gain_on_sale_of_assets", "Gains on disposals of PP&E, businesses, etc."),
    ("other", "Miscellaneous other income components"),
    ("total", "Total of other earnings items"),
    # distraction categories
    ("dividend_income", "Dividends received from investments"),
    ("fx_gain", "Foreign-exchange gains"),
    ("litigation_settlement", "Proceeds from litigation settlements"),
    ("asset_write_downs", "Impairment / write-downs (negative)"),
]

FISCAL_YEARS = [2008, 2009, 2010, 2011]  # 2011 is extra noise

# canonical figures for our question
essential_amounts = {
    # (category, year): amount
    ("interest_income", 2010): 34.0,
    ("total", 2010): 214.0,
    ("interest_income", 2009): 28.0,
    ("total", 2009): 178.0,
    ("interest_income", 2008): 26.0,
    ("total", 2008): 165.0,
}


def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Dimension table for categories
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT
        );
        """
    )

    # Dimension table for fiscal years
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL
        );
        """
    )

    # Fact table (many-to-many between category and fiscal_year)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS earnings_amounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            fiscal_year_id INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(id),
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_years(id)
        );
        """
    )

    conn.commit()


def populate_dimension_tables(conn: sqlite3.Connection):
    """Insert categories and fiscal years into their respective dimension tables."""
    cur = conn.cursor()

    # Insert categories
    cur.executemany(
        "INSERT OR IGNORE INTO categories (name, description) VALUES (?, ?);",
        CATEGORY_ROWS,
    )

    # Insert fiscal years
    cur.executemany(
        "INSERT OR IGNORE INTO fiscal_years (year) VALUES (?);",
        [(y,) for y in FISCAL_YEARS],
    )

    conn.commit()


def _get_category_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT id FROM categories WHERE name = ?;", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Category '{name}' not found – DB not populated correctly.")
    return row[0]


def _get_year_id(cur: sqlite3.Cursor, year: int) -> int:
    cur.execute("SELECT id FROM fiscal_years WHERE year = ?;", (year,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Fiscal year '{year}' missing in DB.")
    return row[0]


def _random_noise_amount(category: str, year: int) -> float:
    """Generate a plausible but irrelevant random value for distraction rows."""
    # use deterministic seed so that DB is reproducible
    random.seed(hash((category, year)) & 0xFFFFFFFF)
    base = random.uniform(10, 120)
    # some categories may be losses (negative)
    if "loss" in category or "write_down" in category:
        base = -abs(base)
    return round(base, 1)


def populate_fact_table(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Pre-compute mapping of names and years to IDs for speed
    cat_id_map = {name: _get_category_id(cur, name) for name, _ in CATEGORY_ROWS}
    year_id_map = {year: _get_year_id(cur, year) for year in FISCAL_YEARS}

    fact_rows = []
    for (cat, year) in [(c[0], y) for c in CATEGORY_ROWS for y in FISCAL_YEARS]:
        if (cat, year) in essential_amounts:
            amt = essential_amounts[(cat, year)]
        else:
            amt = _random_noise_amount(cat, year)
        fact_rows.append((cat_id_map[cat], year_id_map[year], amt))

    cur.executemany(
        "INSERT INTO earnings_amounts (category_id, fiscal_year_id, amount_millions) VALUES (?, ?, ?);",
        fact_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database with a more complex schema."
    )
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path to the sqlite database file to create."
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output).expanduser().resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # If a DB already exists at that path, replace it
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    try:
        create_tables(conn)
        populate_dimension_tables(conn)
        populate_fact_table(conn)
        print(f"Augmented synthetic database created at {db_path}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
