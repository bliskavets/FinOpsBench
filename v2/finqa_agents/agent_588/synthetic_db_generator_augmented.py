import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

# -----------------------------------------------------------------------------
# synthetic_db_generator_augmented.py
# -----------------------------------------------------------------------------
# This script builds an *augmented* SQLite database that is intentionally more
# complex than the one created in `synthetic_db_generator.py`.  The added
# complexity comes from:
#   • Normalised year table
#   • Category information for components
#   • Splitting the 2008 “unrecognized prior service cost and actuarial loss”
#     figure (-111.1) into two distinct components so that an agent must
#     aggregate them to obtain the full amount.
#   • Populating multiple fiscal years and several irrelevant components to add
#     noise.
#
# Even with the added noise, all information required to compute the percentage
# increase in AOCI once unrecognized costs are excluded is still present (in a
# slightly more indirect form).
# -----------------------------------------------------------------------------


###############################################################################
# Helper functions
###############################################################################

def execute_script(conn: sqlite3.Connection, script: str):
    """Helper that executes a multi-statement SQL script."""
    conn.executescript(script)
    conn.commit()


def create_schema(conn: sqlite3.Connection):
    """Create the normalised schema for the augmented database."""
    schema_sql = """
    DROP TABLE IF EXISTS component_balances;
    DROP TABLE IF EXISTS components;
    DROP TABLE IF EXISTS component_categories;
    DROP TABLE IF EXISTS fiscal_years;

    CREATE TABLE fiscal_years (
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        year     INTEGER UNIQUE NOT NULL
    );

    CREATE TABLE component_categories (
        id   INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL
    );

    CREATE TABLE components (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        name        TEXT UNIQUE NOT NULL,
        category_id INTEGER,
        FOREIGN KEY (category_id) REFERENCES component_categories(id)
    );

    CREATE TABLE component_balances (
        id             INTEGER PRIMARY KEY AUTOINCREMENT,
        component_id   INTEGER NOT NULL,
        fiscal_year_id INTEGER NOT NULL,
        amount         REAL    NOT NULL,          -- stored in *millions*
        unit           TEXT    NOT NULL DEFAULT 'million',
        FOREIGN KEY (component_id)   REFERENCES components(id),
        FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_years(id)
    );
    """
    execute_script(conn, schema_sql)


def insert_reference_data(conn: sqlite3.Connection):
    """Populate lookup tables: fiscal_years and component_categories."""
    cur = conn.cursor()

    # Years we will include – more than strictly necessary to add extra rows
    years = [2006, 2007, 2008, 2009]
    cur.executemany("INSERT INTO fiscal_years(year) VALUES (?)", [(y,) for y in years])

    # Component categories (arbitrary for noise / demonstration)
    categories = [
        "OCI components",
        "Pension related",
        "Hedging",
        "Translation",
        "Miscellaneous",
    ]
    cur.executemany("INSERT INTO component_categories(name) VALUES (?)", [(c,) for c in categories])
    conn.commit()


def _cat_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT id FROM component_categories WHERE name = ?", (name,))
    return cur.fetchone()[0]


def insert_components(conn: sqlite3.Connection):
    """Insert all components we want in the DB (both relevant & distractors)."""
    cur = conn.cursor()
    # Map of component name -> (category)
    components = {
        # Relevant components
        "accumulated other comprehensive income": "OCI components",
        "unrecognized prior service cost": "Pension related",
        "unrecognized actuarial gains / losses": "Pension related",
        # Other OCI line items (still real but not needed)
        "foreign currency translation": "Translation",
        "foreign currency hedges": "Hedging",
        "unrealized gain / ( loss ) on securities": "OCI components",
        # Noise components – entirely irrelevant to the target calculation
        "cash flow hedges": "Hedging",
        "pension remeasurement": "Pension related",
        "available-for-sale securities reserve": "Miscellaneous",
    }

    rows: List[Tuple[str, int]] = []
    for comp, cat in components.items():
        rows.append((comp, _cat_id(cur, cat)))
    cur.executemany("INSERT INTO components(name, category_id) VALUES (?, ?)", rows)
    conn.commit()


def _year_id(cur: sqlite3.Cursor, year: int) -> int:
    cur.execute("SELECT id FROM fiscal_years WHERE year = ?", (year,))
    return cur.fetchone()[0]


def _component_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT id FROM components WHERE LOWER(name) = LOWER(?)", (name,))
    return cur.fetchone()[0]


def insert_balances(conn: sqlite3.Connection):
    """Insert balance data (in millions) for several years."""
    cur = conn.cursor()

    # Balances for 2008 – critical year
    balances_2008 = {
        "foreign currency translation": 319.4,
        "foreign currency hedges": 33.0,
        "unrealized gain / ( loss ) on securities": -1.3,
        # Split the ‑111.1 figure into two pieces that must later be summed
        "unrecognized prior service cost": -31.2,
        "unrecognized actuarial gains / losses": -79.9,
        "accumulated other comprehensive income": 240.0,
        # Completely irrelevant 2008 lines
        "cash flow hedges": 12.7,
        "pension remeasurement": -5.4,
        "available-for-sale securities reserve": 7.1,
    }

    # Some dummy data for other years (noise)
    balances_2007 = {
        "foreign currency translation": 368.8,
        "foreign currency hedges": -45.4,
        "unrealized gain / ( loss ) on securities": -1.9,
        "unrecognized prior service cost": -20.0,
        "unrecognized actuarial gains / losses": -11.2,
        "accumulated other comprehensive income": 290.3,
        "cash flow hedges": 9.9,
        "pension remeasurement": -4.1,
        "available-for-sale securities reserve": 6.5,
    }

    balances_2006 = {
        "foreign currency translation": 250.0,
        "accumulated other comprehensive income": 200.0,
        "cash flow hedges": 5.0,
    }

    balances_2009 = {
        "foreign currency translation": 350.0,
        "accumulated other comprehensive income": 260.0,
        "cash flow hedges": 15.0,
    }

    def to_rows(year: int, mapping: dict) -> List[Tuple[int, int, float]]:
        yid = _year_id(cur, year)
        result = []
        for comp, amt in mapping.items():
            cid = _component_id(cur, comp)
            result.append((cid, yid, amt))
        return result

    all_rows = []
    for y, mapping in [
        (2006, balances_2006),
        (2007, balances_2007),
        (2008, balances_2008),
        (2009, balances_2009),
    ]:
        all_rows.extend(to_rows(y, mapping))

    cur.executemany(
        "INSERT INTO component_balances(component_id, fiscal_year_id, amount) VALUES (?, ?, ?)",
        all_rows,
    )

    conn.commit()


###############################################################################
# Entrypoint
###############################################################################

def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    create_schema(conn)
    insert_reference_data(conn)
    insert_components(conn)
    insert_balances(conn)
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate the *augmented* synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite DB.",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()