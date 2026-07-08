import argparse
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

###############################################################################
# Helper functions to create deterministic monthly splits                      #
###############################################################################

def split_evenly(total: int, months: int = 12) -> List[int]:
    """Split *total* into *months* integers whose sum equals *total*.

    The algorithm spreads the remainder (+1) over the first *remainder* months
    to keep things deterministic yet non-uniform. Example: 10 over 3 months →
    [4, 3, 3].
    """
    base = total // months
    remainder = total % months
    return [base + 1 if i < remainder else base for i in range(months)]

###############################################################################
# Data definitions                                                             #
###############################################################################

# Yearly figures pulled from the scenario (in whole US dollars)
YEARLY_SHARE_BASED: Dict[int, int] = {
    2014: 29793,
    2015: 21056,
    2016: 30809,
}

YEARLY_TAX_BENEFIT: Dict[int, int] = {
    2014: 7126,
    2015: 6907,
    2016: 9879,
}

# Distraction categories with arbitrary synthetic numbers
DISTRACTION_CATEGORIES = {
    "Salaries": {
        2014: 350000,
        2015: 365000,
        2016: 380000,
    },
    "Rent": {
        2014: 42000,
        2015: 43000,
        2016: 44000,
    },
}

###############################################################################
# SQLite schema                                                                #
###############################################################################

DDL_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS fiscal_years (
        id      INTEGER PRIMARY KEY AUTOINCREMENT,
        year    INTEGER UNIQUE NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS expense_categories (
        id      INTEGER PRIMARY KEY AUTOINCREMENT,
        name    TEXT UNIQUE NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS monthly_expenses (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        fiscal_year_id  INTEGER NOT NULL,
        category_id     INTEGER NOT NULL,
        month           INTEGER NOT NULL CHECK(month BETWEEN 1 AND 12),
        amount          INTEGER NOT NULL,
        FOREIGN KEY(fiscal_year_id) REFERENCES fiscal_years(id),
        FOREIGN KEY(category_id)    REFERENCES expense_categories(id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS monthly_tax_benefits (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        fiscal_year_id  INTEGER NOT NULL,
        category_id     INTEGER NOT NULL,
        month           INTEGER NOT NULL CHECK(month BETWEEN 1 AND 12),
        amount          INTEGER NOT NULL,
        FOREIGN KEY(fiscal_year_id) REFERENCES fiscal_years(id),
        FOREIGN KEY(category_id)    REFERENCES expense_categories(id)
    );
    """,
]

###############################################################################
# Database construction                                                        #
###############################################################################

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    for ddl in DDL_STATEMENTS:
        cur.execute(ddl)
    conn.commit()


def get_or_create(cur: sqlite3.Cursor, table: str, field: str, value) -> int:
    """Return the primary-key id for *value* in *table*, inserting if needed."""
    cur.execute(f"SELECT id FROM {table} WHERE {field} = ?", (value,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute(f"INSERT INTO {table}({field}) VALUES (?)", (value,))
    return cur.lastrowid


def populate_core_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Insert fiscal years
    year_ids: Dict[int, int] = {}
    for year in sorted(set(list(YEARLY_SHARE_BASED.keys()) + list(DISTRACTION_CATEGORIES["Salaries"].keys()))):
        year_ids[year] = get_or_create(cur, "fiscal_years", "year", year)

    # Insert categories (both the relevant and distractions)
    category_ids: Dict[str, int] = {}
    for cat in ["Share-based compensation"] + list(DISTRACTION_CATEGORIES.keys()):
        category_ids[cat] = get_or_create(cur, "expense_categories", "name", cat)

    # Helper to bulk-insert monthly rows
    def insert_monthly(table: str, data: Dict[int, int], cat_name: str):
        records: List[Tuple[int, int, int, int]] = []
        cat_id = category_ids[cat_name]
        for year, yearly_total in data.items():
            monthly_values = split_evenly(yearly_total)  # 12 entries
            for month_idx, amount in enumerate(monthly_values, start=1):
                records.append((year_ids[year], cat_id, month_idx, amount))
        cur.executemany(
            f"INSERT INTO {table}(fiscal_year_id, category_id, month, amount) VALUES (?, ?, ?, ?)",
            records,
        )

    # Populate the essential category first
    insert_monthly("monthly_expenses", YEARLY_SHARE_BASED, "Share-based compensation")
    insert_monthly("monthly_tax_benefits", YEARLY_TAX_BENEFIT, "Share-based compensation")

    # Populate distraction categories (expenses only, no tax benefit)
    for cat_name, yearly_map in DISTRACTION_CATEGORIES.items():
        insert_monthly("monthly_expenses", yearly_map, cat_name)
        # For distractions, tax benefits are zero – irrelevant noise
        insert_monthly("monthly_tax_benefits", {yr: 0 for yr in yearly_map}, cat_name)

    conn.commit()

###############################################################################
# Entry point                                                                  #
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB with a richer schema."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be written.",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_core_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
