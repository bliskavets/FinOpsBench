import argparse
import os
import sqlite3

"""
Augmented synthetic database generator.
This version introduces additional complexity compared to the minimal v1 database.
The data have been normalised into three tables:
    • balance_categories          – top-level buckets (we care about "litigation_settlements")
    • balance_components          – granular sub-buckets that belong to a category
    • yearly_component_balances   – year-end balances for every component
Only some components actually belong to the question’s category and only those
must be summed to obtain the total ‘liabilities for litigation settlements’ for
any given year.
Extra (irrelevant) categories / components are added intentionally to create
false leads for an agentic solver.

Schema
------
CREATE TABLE balance_categories (
    category_id   INTEGER PRIMARY KEY,
    name          TEXT UNIQUE NOT NULL
);

CREATE TABLE balance_components (
    component_id  INTEGER PRIMARY KEY,
    name          TEXT UNIQUE NOT NULL,
    category_id   INTEGER NOT NULL,
    FOREIGN KEY (category_id) REFERENCES balance_categories(category_id)
);

CREATE TABLE yearly_component_balances (
    year               INTEGER NOT NULL,
    component_id       INTEGER NOT NULL,
    balance_millions   INTEGER NOT NULL,
    PRIMARY KEY (year, component_id),
    FOREIGN KEY (component_id) REFERENCES balance_components(component_id)
);

The numbers for the ‘litigation_settlements’ category match the figures that
appear implicitly in the source document:
    Year-end-2006 total  = 450 + 27  = 477
    Year-end-2007 total  = 380 + 24  = 404
Hence the net change 2007 vs 2006 is               404 – 477 = –73
All other data are purely noise.
"""

LITIGATION_CATEGORY = "litigation_settlements"

# Hard-coded deterministic data – no randomness required.
CATEGORIES = [
    (1, LITIGATION_CATEGORY),
    (2, "general_corporate"),
    (3, "marketing_reserve"),
]

COMPONENTS = [
    # id, name, category_id
    (1, "core_liability_balance", 1),
    (2, "accrued_interest_balance", 1),
    (3, "completed_settlement_offset", 1),      # intentionally zero – distractor
    (4, "corp_tax_payable", 2),
    (5, "corp_deferred_revenue", 2),
    (6, "marketing_accrual", 3),
    (7, "sales_promotions_reserve", 3),
]

# year → {component_id: year-end balance (millions)}
BALANCES = {
    2005: {
        1: 500,
        2: 30,
        3: 0,
        4: 200,
        5: 150,
        6: 80,
        7: 40,
    },
    2006: {
        1: 450,
        2: 27,
        3: 0,
        4: 230,
        5: 160,
        6: 95,
        7: 50,
    },
    2007: {
        1: 380,
        2: 24,
        3: 0,
        4: 210,
        5: 170,
        6: 100,
        7: 55,
    },
    2008: {
        1: 1700,
        2: 36,
        3: 0,
        4: 240,
        5: 190,
        6: 110,
        7: 60,
    },
    2009: {
        1: 1702,
        2: 40,
        3: 0,
        4: 250,
        5: 200,
        6: 115,
        7: 65,
    },
}

def generate_db(db_path: str) -> None:
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE balance_categories (
            category_id   INTEGER PRIMARY KEY,
            name          TEXT UNIQUE NOT NULL
        );

        CREATE TABLE balance_components (
            component_id  INTEGER PRIMARY KEY,
            name          TEXT UNIQUE NOT NULL,
            category_id   INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES balance_categories(category_id)
        );

        CREATE TABLE yearly_component_balances (
            year               INTEGER NOT NULL,
            component_id       INTEGER NOT NULL,
            balance_millions   INTEGER NOT NULL,
            PRIMARY KEY (year, component_id),
            FOREIGN KEY (component_id) REFERENCES balance_components(component_id)
        );
        """
    )

    # Insert categories and components.
    cur.executemany(
        "INSERT INTO balance_categories (category_id, name) VALUES (?, ?);",
        CATEGORIES,
    )
    cur.executemany(
        "INSERT INTO balance_components (component_id, name, category_id) VALUES (?, ?, ?);",
        COMPONENTS,
    )

    # Insert yearly balances.
    rows = []
    for year, comp_dict in BALANCES.items():
        for comp_id, balance in comp_dict.items():
            rows.append((year, comp_id, balance))
    cur.executemany(
        "INSERT INTO yearly_component_balances (year, component_id, balance_millions) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path of the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    generate_db(args.output)


if __name__ == "__main__":
    main()