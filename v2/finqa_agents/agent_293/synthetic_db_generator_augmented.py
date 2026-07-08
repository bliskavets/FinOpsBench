import argparse
import random
import sqlite3
from pathlib import Path

"""
Synthetic Database Generator (augmented version)
================================================
This augmented generator creates a *richer* SQLite database compared with the
minimal version delivered in the earlier step.  The objective is to force an
agent to reason through an additional layer of indirection when answering the
same question (average total intangible assets for 2011-2012, in thousands).

Key design decisions that add complexity:
1.  The **total** amount for a given year no longer exists as a simple column.
    Instead each year is decomposed into multiple *components* whose sum yields
    the desired figure.  An agent must therefore retrieve all components for a
    year and aggregate them to obtain the yearly total before computing the
    average across years.

2.  Additional *decoy years* and *irrelevant financial metrics* are inserted to
    tempt the agent into following false paths.  These extra rows can be safely
    ignored by a correct solver following the intended plan.

Schema
------
1. intangible_components
       id                  INTEGER PRIMARY KEY AUTOINCREMENT
       year                INTEGER            -- reporting year
       component_name      TEXT               -- e.g. 'indefinite-life', 'impairment'
       amount_thousands    INTEGER            -- value can be negative

2. financial_metrics  (a red-herring table; **not** required for the answer)
       id                  INTEGER PRIMARY KEY AUTOINCREMENT
       year                INTEGER
       metric_name         TEXT
       metric_value        REAL
"""

TARGET_TOTALS = {
    # year : total amount (thousands)
    2011: 218_883,
    2012: 204_866,
}

# Pre-defined breakdown for the two target years so that the component sums
# exactly match the desired totals.
DETERMINISTIC_COMPONENTS = {
    2011: {
        "indefinite_life": 225_679,
        "impairment":      -2_000,
        "foreign_currency": -4_796,
    },
    2012: {
        "indefinite_life": 218_883,
        "impairment":     -17_356,
        "foreign_currency":  3_339,
    },
}

# Extra years that serve as noise/decoys.  Components are generated randomly but
# in a reproducible way so that the DB stays stable across runs.
DECOY_YEARS = [2010, 2013, 2014, 2015]
RNG = random.Random(42)  # deterministic RNG for reproducibility


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS intangible_components (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            component_name TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS financial_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            metric_name TEXT NOT NULL,
            metric_value REAL NOT NULL
        );
        """
    )
    conn.commit()


def insert_intangible_components(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert deterministic core data for 2011 and 2012.
    for year, breakdown in DETERMINISTIC_COMPONENTS.items():
        for comp_name, value in breakdown.items():
            cur.execute(
                """
                INSERT INTO intangible_components (year, component_name, amount_thousands)
                VALUES (?, ?, ?);
                """,
                (year, comp_name, value),
            )

    # Insert random decoy component data for other years.
    component_labels = [
        "indefinite_life",
        "impairment",
        "foreign_currency",
        "customer_list",
        "brand_valuation",
    ]
    for year in DECOY_YEARS:
        num_components = RNG.randint(3, 5)
        for _ in range(num_components):
            comp = RNG.choice(component_labels)
            # Generate a random amount between ‑50k and 300k (inclusive)
            value = RNG.randint(-50_000, 300_000)
            cur.execute(
                """
                INSERT INTO intangible_components (year, component_name, amount_thousands)
                VALUES (?, ?, ?);
                """,
                (year, comp, value),
            )
    conn.commit()


def insert_financial_metrics(conn: sqlite3.Connection):
    """Populate the red-herring table with random data."""
    cur = conn.cursor()
    metrics = [
        "net_income",
        "ebitda",
        "operating_margin",
        "cash_conversion",
        "roic",
    ]
    for year in range(2009, 2016):
        for metric in metrics:
            value = RNG.uniform(-10.0, 40.0)  # completely synthetic numbers
            cur.execute(
                """
                INSERT INTO financial_metrics (year, metric_name, metric_value)
                VALUES (?, ?, ?);
                """,
                (year, metric, value),
            )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite DB output path.")
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Create/overwrite database
    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        insert_intangible_components(conn)
        insert_financial_metrics(conn)
        print(f"Augmented synthetic database created at {db_path.resolve()}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
