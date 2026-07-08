import argparse
import sqlite3
import random

"""
This script creates an *augmented* SQLite database that contains a richer, multi-table
representation of the data necessary to answer the question
"What is the percentage change in gross reserves from 2011 to 2012?".

Compared with the minimal version, the augmented DB now introduces:
1.  A breakdown of reserve components per year (table `reserve_components`).
2.  A lookup table describing each component (table `component_lookup`).
3.  A pre-computed yearly gross reserve summary (table `gross_reserves_summary`).
4.  Extraneous financial data that are **not** required to answer the question
    but act as realistic distractors (tables `economic_indicators` and
    `reinsurance_receivables`).

The correct information is still retrievable through a multi-hop path, e.g.:
reserve_components  →  aggregate    →  gross_reserves_summary
but an agent might also go directly to gross_reserves_summary if it discovers it.
Both paths are valid; the presence of irrelevant data makes the environment
harder to navigate.
"""

# ------------------------------ DATA CONSTANTS -----------------------------------
COMPONENTS = [
    ("CEDING_CASE", "Case reserves reported by ceding companies", 1),
    ("ADD_CASE", "Additional case reserves established by the company (assumed reinsurance)", 1),
    ("DIRECT_CASE", "Case reserves established by the company (direct insurance)", 1),
    ("IBNR", "Incurred but not reported reserves", 1),
    # Noise components that are not included in gross reserves
    ("ADM_EXP", "Administrative expense provision (noise)", 0),
]

YEARLY_COMPONENT_VALUES = {
    2010: {
        "CEDING_CASE": 135.4,
        "ADD_CASE": 116.1,
        "DIRECT_CASE": 38.9,
        "IBNR": 264.4,
    },
    2011: {
        "CEDING_CASE": 145.6,
        "ADD_CASE": 102.9,
        "DIRECT_CASE": 40.6,
        "IBNR": 210.9,
    },
    2012: {
        "CEDING_CASE": 138.4,
        "ADD_CASE": 90.6,
        "DIRECT_CASE": 36.7,
        "IBNR": 177.1,
    },
    # Add some extra years with random-ish numbers for distraction
    2013: {
        "CEDING_CASE": 140.0,
        "ADD_CASE": 85.0,
        "DIRECT_CASE": 35.0,
        "IBNR": 160.0,
    },
    2014: {
        "CEDING_CASE": 142.5,
        "ADD_CASE": 92.0,
        "DIRECT_CASE": 37.5,
        "IBNR": 155.0,
    },
}

# ---------------------------- DB CREATION LOGIC ----------------------------------

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS component_lookup (
            component_code TEXT PRIMARY KEY,
            description TEXT,
            include_in_gross INTEGER -- 1 = yes, 0 = no
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reserve_components (
            year INTEGER,
            component_code TEXT,
            amount REAL,
            PRIMARY KEY (year, component_code),
            FOREIGN KEY (component_code) REFERENCES component_lookup(component_code)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS gross_reserves_summary (
            year INTEGER PRIMARY KEY,
            gross_amount REAL
        )
        """
    )

    # Irrelevant (noise) tables ---------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS economic_indicators (
            year INTEGER PRIMARY KEY,
            gdp REAL,
            inflation REAL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reinsurance_receivables (
            year INTEGER PRIMARY KEY,
            amount REAL
        )
        """
    )

    conn.commit()


def populate_component_lookup(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO component_lookup (component_code, description, include_in_gross) VALUES (?, ?, ?);",
        COMPONENTS,
    )
    conn.commit()


def populate_reserve_components_and_summary(conn: sqlite3.Connection):
    cur = conn.cursor()
    component_rows = []
    summary_rows = []

    for year, comps in YEARLY_COMPONENT_VALUES.items():
        gross_total = 0.0
        for code, amount in comps.items():
            component_rows.append((year, code, amount))
            # Determine if the component should be counted toward gross reserves
            include_flag = next(c[2] for c in COMPONENTS if c[0] == code)
            if include_flag:
                gross_total += amount
        summary_rows.append((year, round(gross_total, 1)))

    # Insert components
    cur.executemany(
        "INSERT OR REPLACE INTO reserve_components (year, component_code, amount) VALUES (?, ?, ?);",
        component_rows,
    )
    # Insert summaries
    cur.executemany(
        "INSERT OR REPLACE INTO gross_reserves_summary (year, gross_amount) VALUES (?, ?);",
        summary_rows,
    )

    conn.commit()


def populate_noise_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    random.seed(42)
    economic_rows = []
    receivable_rows = []
    for year in range(2008, 2015):
        gdp = round(random.uniform(15000, 21000), 1)  # billions USD
        inflation = round(random.uniform(1.0, 3.5), 2)  # %
        economic_rows.append((year, gdp, inflation))

        receivable_amount = round(random.uniform(-30.0, -10.0), 1)
        receivable_rows.append((year, receivable_amount))

    cur.executemany(
        "INSERT OR REPLACE INTO economic_indicators (year, gdp, inflation) VALUES (?, ?, ?);",
        economic_rows,
    )
    cur.executemany(
        "INSERT OR REPLACE INTO reinsurance_receivables (year, amount) VALUES (?, ?);",
        receivable_rows,
    )
    conn.commit()


# ------------------------------ MAIN ENTRYPOINT ----------------------------------

def create_augmented_db(path: str):
    conn = sqlite3.connect(path)
    create_tables(conn)
    populate_component_lookup(conn)
    populate_reserve_components_and_summary(conn)
    populate_noise_tables(conn)
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
