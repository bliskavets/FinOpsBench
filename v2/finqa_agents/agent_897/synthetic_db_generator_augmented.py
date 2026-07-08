import argparse
import random
import sqlite3
from datetime import date

"""
synthetic_db_generator_augmented.py
===================================
Creates a richer, more relational SQLite database than the minimal one used in
step-2.  The augmented schema introduces look-up tables and additional noisy
records so that an agent must execute a multi-hop retrieval strategy (via
higher-level tools) to reach the figures needed for the final answer.

Schema
------
components
    id          INTEGER  PK
    name        TEXT     UNIQUE NOT NULL
    category    TEXT     -- e.g. "currency", "pension", etc.

fiscal_years
    id          INTEGER  PK
    year        INTEGER  UNIQUE NOT NULL
    start_date  TEXT     ISO (YYYY-MM-DD)
    end_date    TEXT     ISO (YYYY-MM-DD)

oci_balances
    component_id          INTEGER  FK → components(id)
    year_id               INTEGER  FK → fiscal_years(id)
    pre_tax               REAL     NOT NULL   -- value shown in the original 10-K
    after_tax_adjustment  REAL     NOT NULL   -- contra amount (irrelevant for Q)
    PRIMARY KEY (component_id, year_id)

The answer to the target question depends ONLY on:
    component  = "foreign currency translation"   (pre_tax  = +368.8 for 2007)
    component  = "foreign currency hedges"        (pre_tax  = −45.4 for 2007)
All other rows are synthetic noise.
"""

# ---------------------------------------------------------------------------
#                           DATA DEFINITIONS
# ---------------------------------------------------------------------------

COMPONENTS = [
    ("foreign currency translation", "currency"),
    ("foreign currency hedges", "currency"),
    ("unrealized gains (losses) on securities", "investments"),
    ("unrecognized prior service cost and unrecognized (gain)/loss in actuarial assumptions", "pension"),
    # Extra noise components to mislead an unaware agent
    ("cash flow hedges", "derivatives"),
    ("pension liability adjustment", "pension"),
    ("available-for-sale securities adjustment", "investments"),
]

YEARS = list(range(2005, 2010))  # 2005-2009 inclusive

# Hard-coded ground-truth values required for the task
GROUND_TRUTH_NUMBERS = {
    ("foreign currency translation", 2007): 368.8,
    ("foreign currency hedges", 2007): -45.4,
}


# ---------------------------------------------------------------------------
#                           HELPER FUNCTIONS
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS components (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category TEXT
        );

        CREATE TABLE IF NOT EXISTS fiscal_years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL,
            start_date TEXT,
            end_date TEXT
        );

        CREATE TABLE IF NOT EXISTS oci_balances (
            component_id INTEGER NOT NULL,
            year_id INTEGER NOT NULL,
            pre_tax REAL NOT NULL,
            after_tax_adjustment REAL NOT NULL,
            PRIMARY KEY (component_id, year_id),
            FOREIGN KEY (component_id) REFERENCES components(id),
            FOREIGN KEY (year_id)      REFERENCES fiscal_years(id)
        );
        """
    )
    conn.commit()


def insert_components(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO components (name, category) VALUES (?, ?);",
        COMPONENTS,
    )
    conn.commit()


def insert_fiscal_years(conn: sqlite3.Connection):
    cur = conn.cursor()
    for y in YEARS:
        start = date(y, 1, 1).isoformat()
        end = date(y, 12, 31).isoformat()
        cur.execute(
            "INSERT OR IGNORE INTO fiscal_years (year, start_date, end_date) VALUES (?, ?, ?);",
            (y, start, end),
        )
    conn.commit()


def get_component_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM components WHERE name = ?;", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Component '{name}' not found in DB during population stage.")
    return row[0]


def get_year_id(conn: sqlite3.Connection, year: int) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM fiscal_years WHERE year = ?;", (year,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Fiscal year '{year}' not found in DB during population stage.")
    return row[0]


def random_noise_value() -> float:
    """Return a pseudo-random value in the range [-120, 400] with 1-decimal precision."""
    return round(random.uniform(-120.0, 400.0), 1)


def populate_oci_balances(conn: sqlite3.Connection):
    """Insert one row per (component, year) into oci_balances.
    For ground-truth tuples, use deterministic values; otherwise generate noise.
    The after-tax adjustment is set to a smaller magnitude random value.
    """
    cur = conn.cursor()
    for comp_name, _ in COMPONENTS:
        comp_id = get_component_id(conn, comp_name)
        for yr in YEARS:
            year_id = get_year_id(conn, yr)

            # Determine the pre-tax figure
            pre_tax = GROUND_TRUTH_NUMBERS.get((comp_name, yr), random_noise_value())

            # after-tax adjustment: ±(0–20)% of absolute pre_tax
            adj_sign = 1 if random.random() < 0.5 else -1
            after_tax_adj = round(adj_sign * abs(pre_tax) * random.uniform(0.0, 0.2), 1)

            cur.execute(
                """
                INSERT OR REPLACE INTO oci_balances (component_id, year_id, pre_tax, after_tax_adjustment)
                VALUES (?, ?, ?, ?);
                """,
                (comp_id, year_id, pre_tax, after_tax_adj),
            )
    conn.commit()


# ---------------------------------------------------------------------------
#                                MAIN
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure reproducibility
    random.seed(42)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        insert_components(conn)
        insert_fiscal_years(conn)
        populate_oci_balances(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
