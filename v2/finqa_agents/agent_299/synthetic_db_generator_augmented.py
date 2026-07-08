import argparse
import sqlite3
from pathlib import Path
from random import randint

""" 
Augmented synthetic database generator for the finance scenario.
It introduces several additional tables and many irrelevant rows so that
answering the target question requires the agent to identify and combine
information scattered across different tables while ignoring noise.

Relevant data that MUST remain accessible:
    • total_maturities  -> stored in table `maturities_schedule` (year_label = 'total_maturities')
    • senior notes payable and other debt  -> stored in `debt_amounts` joined with
                                             `debt_category` (category_name = 'Senior Notes Payable and Other Debt',
                                             metric = 'total')
All other inserted rows are distractors.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

###############################################################################
# SQL schema                                                                   
###############################################################################

CREATE_TABLES_SQL = [
    # A detailed maturity schedule for various years
    """
    CREATE TABLE IF NOT EXISTS maturities_schedule (
        year_label TEXT PRIMARY KEY,
        amount     INTEGER NOT NULL       -- stored in thousands of USD
    );
    """,

    # Breakdown of different debt categories (senior notes, commercial paper, etc.)
    """
    CREATE TABLE IF NOT EXISTS debt_category (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        category_name TEXT UNIQUE NOT NULL
    );
    """,

    # Multiple metrics per debt category (face value, carrying value, etc.)
    """
    CREATE TABLE IF NOT EXISTS debt_amounts (
        id               INTEGER PRIMARY KEY AUTOINCREMENT,
        debt_category_id INTEGER NOT NULL,
        metric           TEXT NOT NULL,
        amount           INTEGER NOT NULL,  -- thousands USD
        FOREIGN KEY(debt_category_id) REFERENCES debt_category(id),
        UNIQUE(debt_category_id, metric)
    );
    """,

    # Miscellaneous adjustments – irrelevant to the target calculation
    """
    CREATE TABLE IF NOT EXISTS adjustments (
        name   TEXT PRIMARY KEY,
        amount INTEGER NOT NULL
    );
    """
]

###############################################################################
# Hard-coded authoritative values required for the question                    
###############################################################################

AUTHORITATIVE_VALUES = {
    "total_maturities": 3_347_676,           # thousands USD
    "senior_notes_payable_and_other_debt": 3_360_499  # thousands USD
}

###############################################################################
# Helper functions                                                             
###############################################################################

def _insert_authoritative_data(cur: sqlite3.Cursor):
    """Insert the two ground-truth numbers into the appropriate tables."""

    # 1) Insert total maturities into the schedule table
    cur.execute(
        "INSERT INTO maturities_schedule(year_label, amount) VALUES(?, ?) "
        "ON CONFLICT(year_label) DO UPDATE SET amount = excluded.amount;",
        ("total_maturities", AUTHORITATIVE_VALUES["total_maturities"]),
    )

    # 2) Insert Senior Notes into the debt_category / debt_amounts tables
    cur.execute(
        "INSERT INTO debt_category(category_name) VALUES(?) "
        "ON CONFLICT(category_name) DO NOTHING;",
        ("Senior Notes Payable and Other Debt",),
    )
    cur.execute(
        "SELECT id FROM debt_category WHERE category_name = ?;",
        ("Senior Notes Payable and Other Debt",),
    )
    senior_notes_cat_id = cur.fetchone()[0]

    cur.execute(
        "INSERT INTO debt_amounts(debt_category_id, metric, amount) VALUES(?, ?, ?) "
        "ON CONFLICT(debt_category_id, metric) DO UPDATE SET amount = excluded.amount;",
        (senior_notes_cat_id, "total", AUTHORITATIVE_VALUES["senior_notes_payable_and_other_debt"]),
    )


def _insert_distractor_data(cur: sqlite3.Cursor):
    """Populate the DB with many irrelevant rows to increase complexity."""

    # Populate maturities for individual years (irrelevant to percentage)
    years = ["2008", "2009", "2010", "2011", "2012", "thereafter"]
    for yr in years:
        cur.execute(
            "INSERT OR IGNORE INTO maturities_schedule(year_label, amount) VALUES(?, ?);",
            (yr, randint(50_000, 2_000_000)),
        )

    # Insert random adjustment rows
    for adj in [
        "unamortized_premium",
        "unamortized_discount",
        "fair_value_adjustment",
        "issuance_costs"
    ]:
        cur.execute(
            "INSERT OR IGNORE INTO adjustments(name, amount) VALUES(?, ?);",
            (adj, randint(-20_000, 20_000)),
        )

    # Create several other debt categories with noisy data
    other_categories = [
        "Convertible Notes",
        "Commercial Paper",
        "Revolving Credit Facility",
        "Subordinated Debentures",
    ]
    for cat in other_categories:
        cur.execute(
            "INSERT OR IGNORE INTO debt_category(category_name) VALUES(?);",
            (cat,),
        )
        cur.execute("SELECT id FROM debt_category WHERE category_name = ?;", (cat,))
        cat_id = cur.fetchone()[0]
        for metric in ["face_value", "carrying_value", "total"]:
            cur.execute(
                "INSERT OR IGNORE INTO debt_amounts(debt_category_id, metric, amount) VALUES(?, ?, ?);",
                (cat_id, metric, randint(10_000, 1_000_000)),
            )

###############################################################################
# Main generator logic                                                         
###############################################################################

def generate_augmented_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    for stmt in CREATE_TABLES_SQL:
        cur.execute(stmt)

    # Insert required and distractor data
    _insert_authoritative_data(cur)
    _insert_distractor_data(cur)

    conn.commit()
    conn.close()

###############################################################################
# CLI entry point                                                              
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help=f"Path where the SQLite DB will be stored (default: {DEFAULT_DB_PATH})",
    )
    args = parser.parse_args()

    out_path = Path(args.output)
    if out_path.parent != Path('.'):
        out_path.parent.mkdir(parents=True, exist_ok=True)

    generate_augmented_db(out_path)
    print(f"Augmented synthetic database generated at {out_path.resolve()}")


if __name__ == "__main__":
    main()
