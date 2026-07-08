import argparse
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This generator creates a *richer* SQLite database than the minimal version.
The goal is to keep the information required to answer the target question
accessible, yet buried inside a more realistic financial-reporting schema
that also contains extra, potentially distracting, data.

Schema overview (only main columns shown):

1. years (id PK, calendar_year UNIQUE)
2. adjustment_types (id PK, name UNIQUE, description)
3. adjustment_values (
       year_id  FK -> years.id,
       adjustment_type_id FK -> adjustment_types.id,
       amount_musd REAL,
       PRIMARY KEY(year_id, adjustment_type_id)
   )
4. subsidiary_regions (id PK, name UNIQUE)
5. subsidiary_statutory_data (
       year_id FK -> years.id,
       region_id FK -> subsidiary_regions.id,
       capital_surplus_musd REAL,
       net_income_musd REAL,
       PRIMARY KEY(year_id, region_id)
   )

Only tables (1)-(3) are *needed* for the answer, but tables (4)-(5) add
noise and verisimilitude.
"""

###############################################################################
# Helper functions
###############################################################################

def _create_schema(cur: sqlite3.Cursor) -> None:
    """Create all tables."""
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            calendar_year INTEGER NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS adjustment_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS adjustment_values (
            year_id INTEGER NOT NULL,
            adjustment_type_id INTEGER NOT NULL,
            amount_musd REAL NOT NULL,
            PRIMARY KEY (year_id, adjustment_type_id),
            FOREIGN KEY (year_id) REFERENCES years(id),
            FOREIGN KEY (adjustment_type_id) REFERENCES adjustment_types(id)
        );

        CREATE TABLE IF NOT EXISTS subsidiary_regions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS subsidiary_statutory_data (
            year_id INTEGER NOT NULL,
            region_id INTEGER NOT NULL,
            capital_surplus_musd REAL NOT NULL,
            net_income_musd REAL NOT NULL,
            PRIMARY KEY (year_id, region_id),
            FOREIGN KEY (year_id) REFERENCES years(id),
            FOREIGN KEY (region_id) REFERENCES subsidiary_regions(id)
        );
        """
    )


def _populate_static_tables(cur: sqlite3.Cursor) -> None:
    """Insert rows that rarely change (years, adjustment_types, regions)."""
    # Years we care about, plus a couple of decoys
    years: List[int] = [2006, 2007, 2008, 2009, 2010, 2011]
    cur.executemany(
        "INSERT OR IGNORE INTO years (calendar_year) VALUES (?);",
        [(y,) for y in years],
    )

    # Adjustment types – include several irrelevant ones
    adjustment_types: List[Tuple[str, str]] = [
        ("A&E liabilities discount", "Discounting of asbestos & environmental loss reserves"),
        ("Deferred tax adjustment", "Deferred tax asset / liability re-measurement"),
        ("Investment revaluation", "Fair-value revaluation of investment portfolio"),
        ("Catastrophe reserve adjustment", "CAT reserve strengthening / release"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO adjustment_types (name, description) VALUES (?, ?);",
        adjustment_types,
    )

    # Subsidiary regions – again, some irrelevant
    regions = [
        ("Bermuda",),
        ("United States",),
        ("Europe",),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO subsidiary_regions (name) VALUES (?);",
        regions,
    )


def _populate_adjustment_values(cur: sqlite3.Cursor) -> None:
    """Insert data points for each adjustment type & year."""
    # Helper curry to fetch ids
    def _get_id(table: str, column: str, value):
        row = cur.execute(
            f"SELECT id FROM {table} WHERE {column} = ?", (value,)
        ).fetchone()
        return row[0]

    # Map years → id
    year_ids = {
        year: _get_id("years", "calendar_year", year) for year in [2006, 2007, 2008, 2009, 2010, 2011]
    }
    # Map adj.name → id
    adj_ids = {
        name: _get_id("adjustment_types", "name", name)
        for name in [
            "A&E liabilities discount",
            "Deferred tax adjustment",
            "Investment revaluation",
            "Catastrophe reserve adjustment",
        ]
    }

    # Insert *true* values for our target adjustment type (A&E liabilities)
    ae_values = {
        2007: 140.0,
        2008: 211.0,
        2009: 215.0,
    }
    for yr, amount in ae_values.items():
        cur.execute(
            "INSERT OR REPLACE INTO adjustment_values (year_id, adjustment_type_id, amount_musd) VALUES (?, ?, ?);",
            (year_ids[yr], adj_ids["A&E liabilities discount"], amount),
        )

    # Insert *decoy* values for other adjustment types & years
    import random

    random.seed(42)  # deterministic noise
    for yr in year_ids:
        for adj_name in (name for name in adj_ids if name != "A&E liabilities discount"):
            fake_amount = round(random.uniform(-300, 500), 2)
            cur.execute(
                "INSERT OR REPLACE INTO adjustment_values (year_id, adjustment_type_id, amount_musd) VALUES (?, ?, ?);",
                (year_ids[yr], adj_ids[adj_name], fake_amount),
            )


def _populate_subsidiary_data(cur: sqlite3.Cursor) -> None:
    """Add headline statutory data (not needed for the answer, but realistic)."""
    # Get ids
    year_id_2007 = cur.execute("SELECT id FROM years WHERE calendar_year = 2007").fetchone()[0]
    year_id_2008 = cur.execute("SELECT id FROM years WHERE calendar_year = 2008").fetchone()[0]
    year_id_2009 = cur.execute("SELECT id FROM years WHERE calendar_year = 2009").fetchone()[0]

    bermuda_id = cur.execute("SELECT id FROM subsidiary_regions WHERE name = 'Bermuda'").fetchone()[0]
    us_id = cur.execute("SELECT id FROM subsidiary_regions WHERE name = 'United States'").fetchone()[0]

    # (year_id, region_id, capital_surplus_musd, net_income_musd)
    rows = [
        (year_id_2007, bermuda_id, 8579, 1535),
        (year_id_2008, bermuda_id, 6205, 2196),
        (year_id_2009, bermuda_id, 9299, 2472),
        (year_id_2007, us_id, 5321, 873),
        (year_id_2008, us_id, 5368, 818),
        (year_id_2009, us_id, 5801, 870),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO subsidiary_statutory_data (year_id, region_id, capital_surplus_musd, net_income_musd) VALUES (?, ?, ?, ?);",
        rows,
    )

###############################################################################
# Public entry point
###############################################################################

def create_db(db_path: str = "synthetic_finance.db") -> None:
    """Create and populate the SQLite database."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _populate_static_tables(cur)
    _populate_adjustment_values(cur)
    _populate_subsidiary_data(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
