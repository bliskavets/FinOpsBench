import argparse
import os
import sqlite3
from typing import List, Tuple

"""
This augmented database generator intentionally complicates the schema that
was previously used.  Instead of storing the risk-free rate directly in one
flat table, we now normalise the data across three tables:

1. years                – catalogue of fiscal years that appear in the data
2. assumption_types      – catalogue of Black-Scholes assumption categories
3. assumption_values     – mapping (year, type) → numeric value & unit

The correct answer (the percent change in risk-free rate from 2003 → 2004)
remains *reachable*, but requires two hops:
    • resolve the "risk_free_rate" type_id from assumption_types
    • retrieve its numeric value for each year from assumption_values

Additional irrelevant assumption types and years are added so that an agent
cannot simply fetch the first or only value it finds.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"


def _create_schema(cur: sqlite3.Cursor) -> None:
    """Create all tables for the augmented schema."""
    # Drop existing tables for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS assumption_values;
        DROP TABLE IF EXISTS assumption_types;
        DROP TABLE IF EXISTS years;
        """
    )

    # years catalogue
    cur.execute(
        """
        CREATE TABLE years (
            year INTEGER PRIMARY KEY,
            description TEXT
        )
        """
    )

    # assumption_types catalogue (e.g., risk_free_rate, volatility, etc.)
    cur.execute(
        """
        CREATE TABLE assumption_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL  -- machine-readable identifier
        )
        """
    )

    # assumption_values – the actual numeric figures
    cur.execute(
        """
        CREATE TABLE assumption_values (
            year INTEGER,
            type_id INTEGER,
            value REAL,      -- stored in the unit specified (for rates: percent, not decimal)
            unit TEXT,       -- e.g., '%', 'years'
            PRIMARY KEY (year, type_id),
            FOREIGN KEY (year) REFERENCES years(year),
            FOREIGN KEY (type_id) REFERENCES assumption_types(id)
        )
        """
    )


def _insert_catalogues(cur: sqlite3.Cursor) -> None:
    """Populate the years and assumption_types catalogues with baseline data."""
    # Years that appear in the disclosure – we add a couple of distractor years
    years = [
        (2001, "Fiscal year 2001"),
        (2002, "Fiscal year 2002"),
        (2003, "Fiscal year 2003"),
        (2004, "Fiscal year 2004"),
        (2005, "Fiscal year 2005 (projection)"),
    ]
    cur.executemany("INSERT INTO years (year, description) VALUES (?, ?)", years)

    # Assumption types catalogue – add a handful of misleading but realistic choices
    assumption_types = [
        ("risk_free_rate"),
        ("expected_life"),
        ("volatility_company"),
        ("dividend_yield"),
        ("risk_free_rate_projection"),  # red-herring type
    ]
    cur.executemany("INSERT INTO assumption_types (name) VALUES (?)", [(n,) for n in assumption_types])


def _insert_values(cur: sqlite3.Cursor) -> None:
    """Insert concrete assumption values, including both relevant and irrelevant rows."""
    # Helper to fetch type_id from name
    def type_id(name: str) -> int:
        cur.execute("SELECT id FROM assumption_types WHERE name = ?", (name,))
        row = cur.fetchone()
        if row is None:
            raise KeyError(f"Assumption type '{name}' not found")
        return row[0]

    # Relevant risk-free rate values (unit: %) – taken from disclosure
    rfr_values: List[Tuple[int, int, float, str]] = [
        (2002, type_id("risk_free_rate"), 4.53, "%"),
        (2003, type_id("risk_free_rate"), 4.00, "%"),
        (2004, type_id("risk_free_rate"), 4.23, "%"),
    ]

    # Irrelevant projection values to mislead greedy agents
    rfr_proj_values: List[Tuple[int, int, float, str]] = [
        (2005, type_id("risk_free_rate_projection"), 3.80, "%"),
    ]

    # Other assumption categories (noise data)
    other_values: List[Tuple[int, int, float, str]] = [
        (2003, type_id("expected_life"), 4, "years"),
        (2004, type_id("expected_life"), 4, "years"),
        (2002, type_id("expected_life"), 5, "years"),
        (2003, type_id("volatility_company"), 86.6, "%"),
        (2004, type_id("volatility_company"), 80.6, "%"),
        (2002, type_id("volatility_company"), 92.3, "%"),
        # dividend yield intentionally NULL for some years to increase sparsity
    ]

    all_values = rfr_values + rfr_proj_values + other_values
    cur.executemany(
        "INSERT INTO assumption_values (year, type_id, value, unit) VALUES (?, ?, ?, ?)",
        all_values,
    )


def create_database(db_path: str = DB_DEFAULT_PATH) -> None:
    """Public function that creates the augmented synthetic database."""
    # Ensure containing directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _insert_catalogues(cur)
    _insert_values(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the SQLite DB should be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")