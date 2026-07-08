import argparse
import sqlite3
import random
from typing import List, Tuple

"""
This augmented generator builds a significantly richer schema than the minimal one:

company(id, name)
cash_flow_statement(id, company_id, year)
cash_flow_item(id, statement_id, category, amount_million)

Only a subset of the data (category == 'operating_activities' for company *Intel*)
will be required to solve the target question, but we populate many extra rows
and categories to make the environment noisier and multi-hop.
"""

# Core figures needed for the correct answer (in millions)
INTEL_OPERATING_CF = [
    (2011, 20963),
    (2012, 18884),
    (2013, 20776),
]

# Extra helper – generate plausible but irrelevant cash-flow numbers
def _random_amount(low: int = -25000, high: int = 25000) -> int:
    return random.randint(low, high)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Company master table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS company(
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE
        );
        """
    )

    # Cash-flow statements, one per company/year
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_flow_statement(
            id INTEGER PRIMARY KEY,
            company_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            FOREIGN KEY(company_id) REFERENCES company(id)
        );
        """
    )

    # Individual line items (category granularity)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_flow_item(
            id INTEGER PRIMARY KEY,
            statement_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount_million INTEGER NOT NULL,
            FOREIGN KEY(statement_id) REFERENCES cash_flow_statement(id)
        );
        """
    )

    conn.commit()


def insert_company(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("INSERT OR IGNORE INTO company(name) VALUES(?)", (name,))
    cur.execute("SELECT id FROM company WHERE name = ?", (name,))
    return cur.fetchone()[0]


def populate_intel(cur: sqlite3.Cursor, intel_id: int):
    """Insert Intel cash-flow statements for 2011-2013 with full categories."""
    extra_categories = [
        "investing_activities",
        "financing_activities",
        "fx_effect",
        "net_change_in_cash",
    ]

    for year, operating_val in INTEL_OPERATING_CF:
        # Insert statement shell
        cur.execute(
            "INSERT INTO cash_flow_statement(company_id, year) VALUES(?, ?)",
            (intel_id, year),
        )
        stmt_id = cur.lastrowid

        # Insert the required operating activities line item
        cur.execute(
            "INSERT INTO cash_flow_item(statement_id, category, amount_million) VALUES(?,?,?)",
            (stmt_id, "operating_activities", operating_val),
        )

        # Insert noise categories with random amounts
        for cat in extra_categories:
            cur.execute(
                "INSERT INTO cash_flow_item(statement_id, category, amount_million) VALUES(?,?,?)",
                (stmt_id, cat, _random_amount()),
            )


def populate_other_company(cur: sqlite3.Cursor, company_name: str):
    """Populate an additional company (distractor) with random data."""
    cid = insert_company(cur, company_name)
    # Create statements for a wider year range to add noise
    for year in range(2009, 2015):
        cur.execute(
            "INSERT INTO cash_flow_statement(company_id, year) VALUES(?, ?)",
            (cid, year),
        )
        stmt_id = cur.lastrowid
        for cat in [
            "operating_activities",
            "investing_activities",
            "financing_activities",
            "fx_effect",
            "net_change_in_cash",
        ]:
            cur.execute(
                "INSERT INTO cash_flow_item(statement_id, category, amount_million) VALUES(?,?,?)",
                (stmt_id, cat, _random_amount()),
            )


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # INTEL (the relevant company)
    intel_id = insert_company(cur, "Intel")
    populate_intel(cur, intel_id)

    # Add another tech company for distraction
    populate_other_company(cur, "AMD")

    # Add a totally unrelated company for more noise
    populate_other_company(cur, "Alphabet")

    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB with multiple tables and distractors."
    )
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path to SQLite DB to create"
    )
    args = parser.parse_args()

    # Use deterministic randomness for reproducibility
    random.seed(42)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
