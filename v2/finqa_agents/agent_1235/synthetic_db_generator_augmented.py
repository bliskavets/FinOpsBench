import argparse
import sqlite3
from pathlib import Path
import random
from datetime import datetime

"""
This augmented DB generator intentionally introduces a richer relational
schema and distractor data so that an agent has to traverse more hops (and
ignore irrelevant information) in order to obtain the figures that matter
for the question at hand.

Schema overview
---------------
1. years               (id PK, fiscal_year INTEGER UNIQUE)
2. reserve_categories  (id PK, category_code TEXT UNIQUE, description TEXT)
3. reserve_changes     (id PK, year_id FK, category_id FK, amount REAL,   
                        unit TEXT DEFAULT 'million_barrels')

Extra (distractor) tables that are NOT required to answer the question but
mimic a realistic domain and increase search space:
4. commodity_prices    (id PK, date TEXT ISO, commodity TEXT, price REAL)
5. royalty_regimes     (id PK, effective_from TEXT ISO, min_rate REAL, max_rate REAL)
"""

# -------------------------
# Core (helper) functions
# -------------------------

def _exec_many(cur, query, rows):
    """Helper for executemany with commit handling."""
    cur.executemany(query, rows)


def populate_core_tables(cur):
    """Populate the dimension tables (years & categories) and return lookup maps."""
    # ---- Years dimension ----
    fiscal_years = [2006, 2007, 2008, 2009, 2010]
    _exec_many(
        cur,
        "INSERT INTO years (fiscal_year) VALUES (?)",
        [(y,) for y in fiscal_years],
    )

    # Build a lookup dict year->id
    cur.execute("SELECT id, fiscal_year FROM years")
    year_map = {row[1]: row[0] for row in cur.fetchall()}

    # ---- Reserve categories dimension ----
    categories = [
        ("beginning_of_year", "Opening balance of proved reserves"),
        ("revisions", "Revisions based on updated estimates"),
        ("extensions_discoveries_additions", "Extensions, discoveries and additions"),
        ("acquisitions", "Reserves added via acquisitions"),  # distractor
        ("sales", "Reserves removed via asset sales"),         # distractor
        ("production", "Production for the year"),
        ("end_of_year", "Closing balance of proved reserves"),
    ]
    _exec_many(
        cur,
        "INSERT INTO reserve_categories (category_code, description) VALUES (?, ?)",
        categories,
    )

    cur.execute("SELECT id, category_code FROM reserve_categories")
    cat_map = {row[1]: row[0] for row in cur.fetchall()}

    return year_map, cat_map


def populate_reserve_changes(cur, year_map, cat_map):
    """Populate the fact table with both relevant and distractor data."""
    def make(year, cat, amt):
        return (year_map[year], cat_map[cat], amt, "million_barrels")

    # Ground-truth 2008 figures (needed for the answer)
    rows = [
        make(2008, "beginning_of_year", 421.0),
        make(2008, "revisions", -30.0),
        make(2008, "extensions_discoveries_additions", 6.0),
        make(2008, "production", -9.0),
        make(2008, "end_of_year", 388.0),
    ]

    # Populate other years with random-ish but realistic looking data to act as noise
    random.seed(42)
    for yr in (2006, 2007, 2009, 2010):
        opening = random.randint(350, 500)
        revisions = random.randint(-40, 40)
        additions = random.randint(-10, 20)  # can be negative in rare cases
        acquisitions = random.randint(-5, 15)
        sales = random.randint(-15, 0)
        production = random.randint(-15, -5)
        closing = opening + revisions + additions + acquisitions + sales + production
        rows.extend([
            make(yr, "beginning_of_year", float(opening)),
            make(yr, "revisions", float(revisions)),
            make(yr, "extensions_discoveries_additions", float(additions)),
            make(yr, "acquisitions", float(acquisitions)),
            make(yr, "sales", float(sales)),
            make(yr, "production", float(production)),
            make(yr, "end_of_year", float(closing)),
        ])

    _exec_many(
        cur,
        """
        INSERT INTO reserve_changes (year_id, category_id, amount, unit)
        VALUES (?, ?, ?, ?)
        """,
        rows,
    )


def populate_distractor_tables(cur):
    """Insert noise data unrelated to the final answer."""
    # ---- Commodity prices ----
    prices = []
    today = datetime.utcnow().date()
    commodities = ["WTI", "Brent", "Natural_Gas"]
    for i in range(60):  # last 60 days
        date_str = str(today.replace(day=max(1, (today.day - i))))
        for com in commodities:
            price_val = round(random.uniform(40.0, 120.0), 2)
            prices.append((date_str, com, price_val))

    _exec_many(
        cur,
        "INSERT INTO commodity_prices (price_date, commodity, price_usd_per_bbl) VALUES (?, ?, ?)",
        prices,
    )

    # ---- Royalty regimes ----
    regimes = [
        ("2009-01-01", 0.01, 0.09),
        ("2011-01-01", 0.02, 0.1),
    ]
    _exec_many(
        cur,
        "INSERT INTO royalty_regimes (effective_from, min_rate, max_rate) VALUES (?, ?, ?)",
        regimes,
    )


# -------------------------
# Main DB creation routine
# -------------------------

def create_augmented_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop anything that might exist (idempotency)
    cur.executescript(
        """
        DROP TABLE IF EXISTS reserve_changes;
        DROP TABLE IF EXISTS reserve_categories;
        DROP TABLE IF EXISTS years;
        DROP TABLE IF EXISTS commodity_prices;
        DROP TABLE IF EXISTS royalty_regimes;
        """
    )

    # Create tables
    cur.executescript(
        """
        CREATE TABLE years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL UNIQUE
        );

        CREATE TABLE reserve_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_code TEXT NOT NULL UNIQUE,
            description TEXT
        );

        CREATE TABLE reserve_changes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            unit TEXT DEFAULT 'million_barrels',
            FOREIGN KEY (year_id) REFERENCES years(id),
            FOREIGN KEY (category_id) REFERENCES reserve_categories(id)
        );

        -- Distractor tables below
        CREATE TABLE commodity_prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            price_date TEXT NOT NULL,
            commodity TEXT NOT NULL,
            price_usd_per_bbl REAL NOT NULL
        );

        CREATE TABLE royalty_regimes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            effective_from TEXT NOT NULL,
            min_rate REAL NOT NULL,
            max_rate REAL NOT NULL
        );
        """
    )

    # Populate data
    year_map, cat_map = populate_core_tables(cur)
    populate_reserve_changes(cur, year_map, cat_map)
    populate_distractor_tables(cur)

    conn.commit()
    conn.close()


# -------------------------
# CLI entry-point
# -------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be stored",
    )
    args = parser.parse_args()

    db_file = Path(args.output)
    if db_file.exists():
        db_file.unlink()  # Start fresh each time for reproducibility

    create_augmented_db(str(db_file))


if __name__ == "__main__":
    main()
