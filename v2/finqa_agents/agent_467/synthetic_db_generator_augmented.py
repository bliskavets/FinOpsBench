import argparse
import sqlite3
import os
from random import randint, choice, seed

"""
Augmented synthetic database generator.
We enrich the schema so that solving the task requires
navigating through several relational joins while adding
irrelevant (distractor) data that should not influence the
correct answer.
"""

def initialise_schema(cur):
    # 1. Asset classes table
    cur.execute(
        """
        CREATE TABLE asset_classes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            category TEXT
        );
        """
    )

    # 2. Plan types (different kinds of pension vehicles)
    cur.execute(
        """
        CREATE TABLE plan_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );
        """
    )

    # 3. Plan years (links a plan type with a fiscal year)
    cur.execute(
        """
        CREATE TABLE plan_years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_type_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            FOREIGN KEY(plan_type_id) REFERENCES plan_types(id)
        );
        """
    )

    # 4. Permitted ranges (the actual numbers we will need)
    cur.execute(
        """
        CREATE TABLE permitted_ranges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_class_id INTEGER NOT NULL,
            plan_year_id INTEGER NOT NULL,
            min_percent INTEGER NOT NULL,
            max_percent INTEGER NOT NULL,
            FOREIGN KEY(asset_class_id) REFERENCES asset_classes(id),
            FOREIGN KEY(plan_year_id) REFERENCES plan_years(id)
        );
        """
    )


def populate_reference_data(cur):
    # Insert asset classes
    assets = [
        ("U.S. Equities", "Public Equity"),
        ("International Equities", "Public Equity"),
        ("Fixed Income Securities", "Debt"),
        ("Alternative Investments", "Alternatives"),
        # Irrelevant extra classes to increase complexity
        ("Commodities", "Alternatives"),
        ("Emerging Market Debt", "Debt"),
        ("Private Equity", "Alternatives"),
    ]
    cur.executemany("INSERT INTO asset_classes(name, category) VALUES(?, ?);", assets)

    # Insert plan types
    plans = [
        ("Master Trust",),
        ("Supplemental Plan",),
    ]
    cur.executemany("INSERT INTO plan_types(name) VALUES(?);", plans)

    # Insert plan years 2017-2019 for each plan type
    cur.execute("SELECT id FROM plan_types;")
    plan_type_rows = cur.fetchall()
    plan_year_rows = []
    for plan_type_id, in plan_type_rows:
        for yr in (2017, 2018, 2019):
            plan_year_rows.append((plan_type_id, yr))
    cur.executemany(
        "INSERT INTO plan_years(plan_type_id, fiscal_year) VALUES(?, ?);",
        plan_year_rows,
    )


def populate_permitted_ranges(cur):
    # Deterministic randomness for consistent DB generation
    seed(42)

    # Helper to fetch IDs quickly
    def get_id(table, name_col, value):
        cur.execute(f"SELECT id FROM {table} WHERE {name_col} = ?", (value,))
        row = cur.fetchone()
        return row[0]

    # Convenience mapping
    u_s_equities_id = get_id("asset_classes", "name", "U.S. Equities")
    intl_equities_id = get_id("asset_classes", "name", "International Equities")
    fixed_income_id = get_id("asset_classes", "name", "Fixed Income Securities")
    alternative_id = get_id("asset_classes", "name", "Alternative Investments")

    # Get plan_year ids
    def plan_year_id(plan_name, yr):
        cur.execute(
            """
            SELECT py.id
            FROM plan_years py
            JOIN plan_types pt ON pt.id = py.plan_type_id
            WHERE pt.name = ? AND py.fiscal_year = ?
            """,
            (plan_name, yr),
        )
        return cur.fetchone()[0]

    # Insert the real data point we need: Master Trust 2018 – values from scenario
    master_2018_id = plan_year_id("Master Trust", 2018)
    core_rows = [
        (u_s_equities_id, master_2018_id, 15, 36),
        (intl_equities_id, master_2018_id, 10, 29),
        (fixed_income_id, master_2018_id, 25, 50),
        (alternative_id, master_2018_id, 10, 25),
    ]

    cur.executemany(
        """
        INSERT INTO permitted_ranges(asset_class_id, plan_year_id, min_percent, max_percent)
        VALUES(?, ?, ?, ?);
        """,
        core_rows,
    )

    # Populate distractor rows for other years and plan types with random-ish ranges
    cur.execute("SELECT id, name FROM asset_classes;")
    asset_rows = cur.fetchall()

    cur.execute("SELECT id, fiscal_year FROM plan_years WHERE fiscal_year != 2018;")
    other_plan_years = cur.fetchall()

    distractor_rows = []
    for asset_id, _ in asset_rows:
        for plan_year_id_val, _ in other_plan_years:
            # Generate a plausible but random range
            lo = randint(5, 30)
            hi = lo + randint(5, 40)
            distractor_rows.append((asset_id, plan_year_id_val, lo, hi))

    # Also insert random ranges for Supplemental Plan 2018 to create extra potential confusion
    supplemental_2018_id = plan_year_id("Supplemental Plan", 2018)
    for asset_id, _ in asset_rows:
        lo = randint(5, 30)
        hi = lo + randint(5, 40)
        distractor_rows.append((asset_id, supplemental_2018_id, lo, hi))

    cur.executemany(
        "INSERT INTO permitted_ranges(asset_class_id, plan_year_id, min_percent, max_percent) VALUES(?, ?, ?, ?);",
        distractor_rows,
    )


def initialise_database(conn):
    cur = conn.cursor()
    initialise_schema(cur)
    populate_reference_data(cur)
    populate_permitted_ranges(cur)
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database.",
    )
    args = parser.parse_args()

    # Allow repeatable generation
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        initialise_database(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()