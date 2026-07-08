import argparse
import random
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
#  Synthetic DB generator – AUGMENTED VERSION (richer schema & extra distractors)
# ---------------------------------------------------------------------------

"""
This generator builds a more elaborate SQLite database intended to make the
environment harder for an autonomous agent.  The basic information required to
answer the question is still present, but it is now buried in a relational
schema with additional tables and many irrelevant rows.
"""

def drop_if_exists(conn: sqlite3.Connection, table_name: str):
    conn.execute(f"DROP TABLE IF EXISTS {table_name}")


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Clean-up first so the script is idempotent
    for tbl in [
        "hedge_values",
        "hedge_categories",
        "reporting_years",
        "hedge_adjustments",
        "counterparty",
    ]:
        drop_if_exists(conn, tbl)

    # Reporting years (dimension)
    cur.execute(
        """
        CREATE TABLE reporting_years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL UNIQUE,
            notes TEXT
        )
        """
    )

    # Hedge categories (dimension)
    cur.execute(
        """
        CREATE TABLE hedge_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            portfolio_group TEXT -- e.g. credit, market, operational
        )
        """
    )

    # Actual values (fact table)
    cur.execute(
        """
        CREATE TABLE hedge_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            value_millions REAL NOT NULL,
            FOREIGN KEY (year_id) REFERENCES reporting_years(id),
            FOREIGN KEY (category_id) REFERENCES hedge_categories(id)
        )
        """
    )

    # Totally irrelevant table to mislead an agent
    cur.execute(
        """
        CREATE TABLE hedge_adjustments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            value_id INTEGER,
            accounting_standard TEXT,
            adjustment REAL,
            FOREIGN KEY (value_id) REFERENCES hedge_values(id)
        )
        """
    )

    # Another irrelevant table: counterparty data
    cur.execute(
        """
        CREATE TABLE counterparty (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            rating TEXT,
            exposure_millions REAL
        )
        """
    )

    conn.commit()


def populate_reference_tables(conn: sqlite3.Connection):
    """Insert rows into dimension tables and return mapping dictionaries."""
    cur = conn.cursor()

    # Years we care about *plus* some extras
    years = [2009, 2010, 2011, 2012, 2013, 2014]
    cur.executemany(
        "INSERT INTO reporting_years (fiscal_year, notes) VALUES (?, ?)",
        [(y, f"Auto-generated row for {y}") for y in years],
    )

    # Categories: the two important ones + lots of noise
    categories = [
        ("hedges of loans and lending-related commitments", "credit"),
        ("cva and hedges of cva", "credit"),
        ("equity hedges", "market"),
        ("interest-rate swaps", "market"),
        ("fx forwards", "market"),
        ("operational risk coverage", "operational"),
    ]
    cur.executemany(
        "INSERT INTO hedge_categories (name, portfolio_group) VALUES (?, ?)",
        categories,
    )
    conn.commit()

    # Build mapping dictionaries for convenience
    year_map = {
        row[1]: row[0] for row in cur.execute("SELECT id, fiscal_year FROM reporting_years")
    }
    cat_map = {
        row[1]: row[0] for row in cur.execute("SELECT id, name FROM hedge_categories")
    }
    return year_map, cat_map


def populate_fact_table(conn: sqlite3.Connection, year_map, cat_map):
    cur = conn.cursor()

    # Insert the key values required for the task (taken from original simple DB)
    key_data = [
        (2013, "hedges of loans and lending-related commitments", -142),
        (2013, "cva and hedges of cva", -130),
        (2012, "hedges of loans and lending-related commitments", -163),
        (2012, "cva and hedges of cva", 127),
        (2011, "hedges of loans and lending-related commitments", -32),
        (2011, "cva and hedges of cva", -769),
    ]

    # Add distractor data for other categories and years
    random.seed(42)
    distractor_years = [2009, 2010, 2014]
    distractor_categories = [
        "equity hedges",
        "interest-rate swaps",
        "fx forwards",
        "operational risk coverage",
    ]
    distractor_data = []
    for y in distractor_years:
        for cat in distractor_categories:
            val = random.uniform(-500, 500)  # some random gains / losses
            distractor_data.append((y, cat, val))

    all_rows = key_data + distractor_data

    rows_to_insert = [
        (year_map[y], cat_map[cat], val) for (y, cat, val) in all_rows
    ]
    cur.executemany(
        "INSERT INTO hedge_values (year_id, category_id, value_millions) VALUES (?, ?, ?)",
        rows_to_insert,
    )
    conn.commit()

    # Populate hedge_adjustments with meaningless data linked to some rows
    value_ids = [row[0] for row in cur.execute("SELECT id FROM hedge_values" ).fetchall()]
    for val_id in value_ids:
        cur.execute(
            "INSERT INTO hedge_adjustments (value_id, accounting_standard, adjustment) VALUES (?, ?, ?)",
            (val_id, random.choice(["US GAAP", "IFRS"]), random.uniform(-50, 50)),
        )
    conn.commit()

    # Insert irrelevant counterparty exposures
    counterparties = [
        ("Counterparty A", "A+", 1200.0),
        ("Counterparty B", "BBB", 860.0),
        ("Counterparty C", "AA-", 430.0),
    ]
    cur.executemany(
        "INSERT INTO counterparty (name, rating, exposure_millions) VALUES (?, ?, ?)",
        counterparties,
    )
    conn.commit()


def main(output_path: str):
    # Ensure directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        year_map, cat_map = populate_reference_tables(conn)
        populate_fact_table(conn, year_map, cat_map)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance DB with extra complexity."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    main(args.output)
