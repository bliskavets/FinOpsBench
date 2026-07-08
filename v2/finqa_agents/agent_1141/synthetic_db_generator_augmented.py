import argparse
import os
import sqlite3
from typing import List, Tuple


###############################################################################
# Synthetic Augmented Finance DB Generator                                   #
###############################################################################
# This script builds a considerably more elaborate database schema compared
# to the minimal version created in `synthetic_db_generator.py`.  The goal is
# to force multi-hop reasoning for any agent that tries to discover the answer
# to the question "What is the highest revenue observed in this period?" while
# also adding plenty of distracting information.
#
# Schema overview (foreign-keys omitted for brevity):
#   companies                (id, name)
#   financial_statements     (id, company_id, fiscal_year, statement_type)
#   income_statement_items   (id, statement_id, item_name, amount)
#   segments                 (id, company_id, name)
#   segment_financials       (id, segment_id, fiscal_year, revenue,
#                             operating_income)
#   currency_rates           (year, currency, usd_rate)
#
# Only a subset of these tables is required to answer the target question;
# the rest is noise intended to mislead simplistic approaches.
###############################################################################

def _exec(cur: sqlite3.Cursor, qry: str):
    """Helper that executes a query with PRAGMA foreign_keys enforcement."""
    cur.execute(qry)


def create_augmented_db(db_path: str):
    # Wipe previous DB, if any
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Core master data – companies
    # ---------------------------------------------------------------------
    _exec(
        cur,
        """
        CREATE TABLE companies (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT NOT NULL UNIQUE
        );
        """,
    )

    companies = ["Aon", "FooCorp", "BarCorp"]
    cur.executemany("INSERT INTO companies (name) VALUES (?);", [(c,) for c in companies])

    # Fetch generated IDs so that we can maintain FK relations deterministically
    cur.execute("SELECT id, name FROM companies;")
    company_id_map = {name: cid for cid, name in cur.fetchall()}

    # ---------------------------------------------------------------------
    # Financial statement metadata
    # ---------------------------------------------------------------------
    _exec(
        cur,
        """
        CREATE TABLE financial_statements (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id      INTEGER NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            statement_type  TEXT NOT NULL,          -- e.g., 'income_statement'
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """,
    )

    # Input data for statements – only three years per company
    statement_rows: List[Tuple[int, int, str]] = []  # (company_id, fiscal_year, statement_type)
    for comp in companies:
        cid = company_id_map[comp]
        for yr in (2009, 2010, 2011):
            statement_rows.append((cid, yr, "income_statement"))
    cur.executemany(
        "INSERT INTO financial_statements (company_id, fiscal_year, statement_type) VALUES (?, ?, ?);",
        statement_rows,
    )

    # Map (company, year) -> statement_id for later inserts
    cur.execute("SELECT id, company_id, fiscal_year FROM financial_statements;")
    stmt_map = {}
    for sid, cid, yr in cur.fetchall():
        stmt_map[(cid, yr)] = sid

    # ---------------------------------------------------------------------
    # Income statement items (fine-grained rows per item)
    # ---------------------------------------------------------------------
    _exec(
        cur,
        """
        CREATE TABLE income_statement_items (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            statement_id INTEGER NOT NULL,
            item_name    TEXT NOT NULL,
            amount       REAL NOT NULL,
            FOREIGN KEY (statement_id) REFERENCES financial_statements(id)
        );
        """,
    )

    # Helper function to append rows
    income_items: List[Tuple[int, str, float]] = []

    def add_income_item(company: str, year: int, item: str, amount: float):
        sid = stmt_map[(company_id_map[company], year)]
        income_items.append((sid, item, amount))

    # True values for Aon (these numbers will ultimately lead to the answer 4501)
    add_income_item("Aon", 2009, "revenue", 1267)
    add_income_item("Aon", 2010, "revenue", 2111)
    add_income_item("Aon", 2011, "revenue", 4501)
    add_income_item("Aon", 2009, "operating_income", 203)
    add_income_item("Aon", 2010, "operating_income", 234)
    add_income_item("Aon", 2011, "operating_income", 448)

    # Plausible but distracting data for other companies
    noisy_revenues = {
        "FooCorp": {2009: 5000, 2010: 6200, 2011: 6500},  # higher revenues – red herring
        "BarCorp": {2009: 800, 2010: 900, 2011: 950},
    }
    for comp, yearly in noisy_revenues.items():
        for yr, rev in yearly.items():
            add_income_item(comp, yr, "revenue", rev)
            add_income_item(comp, yr, "operating_income", rev * 0.15)  # random ratio

    # Insert all accumulated income items
    cur.executemany(
        "INSERT INTO income_statement_items (statement_id, item_name, amount) VALUES (?, ?, ?);",
        income_items,
    )

    # ---------------------------------------------------------------------
    # Optional segment-level data – mostly irrelevant noise
    # ---------------------------------------------------------------------
    _exec(
        cur,
        """
        CREATE TABLE segments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER NOT NULL,
            name        TEXT NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """,
    )

    _exec(
        cur,
        """
        CREATE TABLE segment_financials (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id      INTEGER NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            revenue         REAL,
            operating_income REAL,
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        );
        """,
    )

    # Create a couple of segments for Aon with random numbers
    cur.execute("INSERT INTO segments (company_id, name) VALUES (?, ?);", (company_id_map["Aon"], "HR Solutions"))
    cur.execute("INSERT INTO segments (company_id, name) VALUES (?, ?);", (company_id_map["Aon"], "Risk Solutions"))
    hr_seg_id, risk_seg_id = [row[0] for row in cur.execute("SELECT id FROM segments WHERE company_id = ?;", (company_id_map["Aon"],))]

    seg_rows = []
    for yr in (2009, 2010, 2011):
        seg_rows.append((hr_seg_id, yr, [400, 500, 700][yr - 2009], [50, 55, 70][yr - 2009]))
        seg_rows.append((risk_seg_id, yr, [700, 900, 1100][yr - 2009], [90, 100, 120][yr - 2009]))
    cur.executemany(
        "INSERT INTO segment_financials (segment_id, fiscal_year, revenue, operating_income) VALUES (?, ?, ?, ?);",
        seg_rows,
    )

    # ---------------------------------------------------------------------
    # Currency rates – pure distraction
    # ---------------------------------------------------------------------
    _exec(
        cur,
        """
        CREATE TABLE currency_rates (
            year        INTEGER,
            currency    TEXT,
            usd_rate    REAL,
            PRIMARY KEY (year, currency)
        );
        """,
    )

    currency_rows = [
        (2009, "EUR", 1.39),
        (2010, "EUR", 1.33),
        (2011, "EUR", 1.39),
    ]
    cur.executemany("INSERT INTO currency_rates (year, currency, usd_rate) VALUES (?, ?, ?);", currency_rows)

    conn.commit()
    conn.close()


###############################################################################
# Command-line entry-point                                                    #
###############################################################################
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Target path for the generated SQLite database.",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)

    print(f"Augmented synthetic finance database created at: {args.output}")
