import argparse
import os
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

###############################################################################
# Synthetic *augmented* database generator.
#
# In contrast to the minimal database created in `synthetic_db_generator.py`,
# this script creates a richer financial schema intended to make the retrieval
# path for the target information longer (and therefore harder for an agentic
# model).  The final answer – the % change in Celanese’s R&D expense from 2015
# to 2016 – remains obtainable, but it now requires joining / navigating
# several tables while ignoring a substantial amount of irrelevant but
# potentially distracting data.
###############################################################################

def create_schema(cur: sqlite3.Cursor):
    """Create all tables used in the augmented schema."""

    # Basic company registry
    cur.execute(
        """
        CREATE TABLE companies (
            company_id      INTEGER PRIMARY KEY,
            ticker          TEXT NOT NULL,
            company_name    TEXT NOT NULL
        );
        """
    )

    # Each annual filing (e.g. 10-K) gets a statement header row
    cur.execute(
        """
        CREATE TABLE annual_statements (
            statement_id    INTEGER PRIMARY KEY,
            company_id      INTEGER NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            filing_type     TEXT NOT NULL,   -- e.g. '10-K', '20-F', etc.
            currency        TEXT NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );
        """
    )

    # Individual line-items belonging to a particular statement
    cur.execute(
        """
        CREATE TABLE statement_line_items (
            line_item_id    INTEGER PRIMARY KEY,
            statement_id    INTEGER NOT NULL,
            line_label      TEXT NOT NULL,   -- e.g. 'Revenue', 'Research and Development Expense'
            value_million   REAL NOT NULL,   -- stored in millions of the statement's currency
            FOREIGN KEY (statement_id) REFERENCES annual_statements(statement_id)
        );
        """
    )

    # Quarter-level R&D breakdown (extra, not strictly needed but adds noise)
    cur.execute(
        """
        CREATE TABLE rd_quarterly_breakdown (
            breakdown_id    INTEGER PRIMARY KEY,
            company_id      INTEGER NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            fiscal_quarter  INTEGER NOT NULL,  -- 1..4
            amount_million  REAL NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );
        """
    )


def insert_companies(cur: sqlite3.Cursor) -> int:
    """Insert a handful of companies. Return the company_id for Celanese."""
    companies: List[Tuple[str, str]] = [
        ("CE", "Celanese"),
        ("FAB", "Fabrikam Inc."),
        ("GLX", "Globex Corp."),
        ("INM", "Initech Manufacturing"),
    ]
    cur.executemany("INSERT INTO companies (ticker, company_name) VALUES (?, ?);", companies)

    # Retrieve Celanese's ID (ticker CE)
    cur.execute("SELECT company_id FROM companies WHERE ticker = 'CE';")
    (celanese_id,) = cur.fetchone()
    return celanese_id


def insert_annual_statements(cur: sqlite3.Cursor, celanese_id: int):
    """Insert annual statement headers for Celanese and several dummy companies."""
    statement_rows: List[Tuple[int, int, str, str]] = []  # company_id, fiscal_year, filing_type, currency

    # Celanese – years we actually need (plus an extra year for distraction)
    for yr in [2014, 2015, 2016, 2017, 2018]:
        statement_rows.append((celanese_id, yr, "10-K", "USD"))

    # Fake companies with overlapping years to increase clutter
    cur.execute("SELECT company_id FROM companies WHERE company_id != ?;", (celanese_id,))
    other_company_ids = [row[0] for row in cur.fetchall()]
    for cid in other_company_ids:
        for yr in [2015, 2016, 2017]:
            currency = random.choice(["USD", "EUR", "JPY"])
            filing_type = random.choice(["10-K", "20-F"])
            statement_rows.append((cid, yr, filing_type, currency))

    cur.executemany(
        """
        INSERT INTO annual_statements (company_id, fiscal_year, filing_type, currency)
        VALUES (?, ?, ?, ?);
        """,
        statement_rows,
    )


def _get_statement_id(cur: sqlite3.Cursor, company_id: int, fiscal_year: int) -> int:
    cur.execute(
        """
        SELECT statement_id
        FROM annual_statements
        WHERE company_id = ? AND fiscal_year = ?
        LIMIT 1;
        """,
        (company_id, fiscal_year),
    )
    row = cur.fetchone()
    if not row:
        raise RuntimeError("Statement header not found for the given year.")
    return row[0]


def insert_line_items(cur: sqlite3.Cursor, celanese_id: int):
    """Populate line-items.  Only some of them are relevant to the task."""

    # Ground-truth R&D numbers for Celanese (in millions USD)
    rd_mapping = {2015: 119.0, 2016: 78.0, 2017: 72.0}

    # Other line labels & random data to act as distractors
    other_labels = [
        "Revenue",
        "Cost of Goods Sold",
        "Selling, General & Administrative Expense",
        "Operating Income",
        "Net Income",
    ]

    # Insert Celanese line-items
    for year, rd_value in rd_mapping.items():
        stmt_id = _get_statement_id(cur, celanese_id, year)
        # Insert the *needed* R&D line
        cur.execute(
            """
            INSERT INTO statement_line_items (statement_id, line_label, value_million)
            VALUES (?, ?, ?);
            """,
            (stmt_id, "Research and Development Expense", rd_value),
        )

        # Insert random distractor lines for Celanese
        for label in other_labels:
            fake_value = round(random.uniform(500, 5000), 1)
            cur.execute(
                """
                INSERT INTO statement_line_items (statement_id, line_label, value_million)
                VALUES (?, ?, ?);
                """,
                (stmt_id, label, fake_value),
            )

    # Insert data for other companies (completely irrelevant)
    cur.execute("SELECT company_id FROM companies WHERE company_id != ?;", (celanese_id,))
    other_company_ids = [row[0] for row in cur.fetchall()]

    for cid in other_company_ids:
        for yr in [2015, 2016, 2017]:
            stmt_id = _get_statement_id(cur, cid, yr)
            # For symmetry create a line item that *looks* like R&D but with random values
            rd_val = round(random.uniform(50, 300), 1)
            cur.execute(
                "INSERT INTO statement_line_items (statement_id, line_label, value_million) VALUES (?, 'Research and Development Expense', ?);",
                (stmt_id, rd_val),
            )
            # plus some other random items
            for label in ["Revenue", "Cost of Goods Sold"]:
                cur.execute(
                    "INSERT INTO statement_line_items (statement_id, line_label, value_million) VALUES (?, ?, ?);",
                    (stmt_id, label, round(random.uniform(400, 10000), 1)),
                )


def insert_quarterly_breakdown(cur: sqlite3.Cursor, celanese_id: int):
    """Create quarterly R&D rows to add another layer of (unneeded) detail."""
    # Use the *real* annual values split randomly across four quarters but summing correctly
    annual_totals = {2015: 119.0, 2016: 78.0, 2017: 72.0}

    for yr, total in annual_totals.items():
        remaining = total
        # Generate 3 random splits; final quarter gets the remainder to keep arithmetic correct
        partials = [round(random.uniform(0.15, 0.35) * total, 2) for _ in range(3)]
        partials.append(round(total - sum(partials), 2))
        random.shuffle(partials)
        for q, val in enumerate(partials, start=1):
            cur.execute(
                """
                INSERT INTO rd_quarterly_breakdown (company_id, fiscal_year, fiscal_quarter, amount_million)
                VALUES (?, ?, ?, ?);
                """,
                (celanese_id, yr, q, val),
            )

###############################################################################
# Main entry point
###############################################################################


def create_augmented_database(db_path: str):
    # Ensure idempotency: delete file if it already exists
    if Path(db_path).exists():
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Schema
    create_schema(cur)

    # 2. Data population
    celanese_id = insert_companies(cur)
    insert_annual_statements(cur, celanese_id)
    insert_line_items(cur, celanese_id)
    insert_quarterly_breakdown(cur, celanese_id)

    # Finalise
    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Location where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
