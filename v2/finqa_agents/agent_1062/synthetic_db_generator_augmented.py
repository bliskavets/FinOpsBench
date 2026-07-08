import argparse
import sqlite3
from pathlib import Path

"""Synthetic database generator (augmented version)
----------------------------------------------------
This script builds a noticeably more elaborate schema than the minimal one
created in `synthetic_db_generator.py`.  The purpose is to introduce
additional joins, extra (irrelevant) entities and misleading rows so that an
agent has to reason through a slightly more complex path in order to obtain
the figures that matter for the question at hand.

Schema (high-level):
1. companies               – master list of companies in the synthetic world
2. financial_statements    – one record per company, year and statement type
3. line_items              – individual line items (metrics) that belong to a
                              specific financial statement

For our task we ultimately need four numeric inputs for company "3M" in fiscal
year 2007:
  • short_term_debt   (millions USD)
  • long_term_debt    (millions USD)
  • cash_equivalents  (millions USD)
  • marketable_sec    (millions USD)

Total debt = short_term + long_term  ⇒  1st hop
Cash & equivalents = cash_equiv + marketable_sec  ⇒  2nd hop
Ratio = total_debt / cash_equiv_total             ⇒  final hop

Two extra companies and extra years/metrics are inserted to create noise.
"""

# ---------------------------------------------------------------------------
# Helpers to build / seed the database
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS companies (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS financial_statements (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id      INTEGER NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            statement_type  TEXT NOT NULL,             -- e.g. balance_sheet
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );

        CREATE TABLE IF NOT EXISTS line_items (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            statement_id        INTEGER NOT NULL,
            metric_key          TEXT NOT NULL,         -- e.g. short_term_debt
            amount              REAL NOT NULL,         -- amounts are in millions
            unit                TEXT DEFAULT 'million_usd',
            FOREIGN KEY (statement_id) REFERENCES financial_statements(id)
        );
        """
    )
    conn.commit()


def _insert_company(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.execute("INSERT INTO companies(name) VALUES (?)", (name,))
    return cur.lastrowid


def _insert_statement(conn: sqlite3.Connection, company_id: int, year: int, stmt_type: str) -> int:
    cur = conn.execute(
        """INSERT INTO financial_statements (company_id, fiscal_year, statement_type)
            VALUES (?, ?, ?)
        """,
        (company_id, year, stmt_type),
    )
    return cur.lastrowid


def _insert_line_items(conn: sqlite3.Connection, statement_id: int, items: dict):
    rows = [
        (statement_id, metric, float(amount)) for metric, amount in items.items()
    ]
    conn.executemany(
        "INSERT INTO line_items (statement_id, metric_key, amount) VALUES (?, ?, ?)",
        rows,
    )


def populate_data(conn: sqlite3.Connection):
    """Populate the database with both relevant and distracting data."""

    # ---------- Relevant company: 3M ---------- #
    three_m_id = _insert_company(conn, "3M")

    # Balance-sheet 2007 (relevant figures split across multiple metrics)
    stmt_3m_2007 = _insert_statement(conn, three_m_id, 2007, "balance_sheet")
    _insert_line_items(
        conn,
        stmt_3m_2007,
        {
            "short_term_debt": 1200.0,
            "long_term_debt": 3720.0,
            "cash_equivalents": 2000.0,
            "marketable_securities": 955.0,
            # extra noise rows
            "inventory": 1800.0,
            "accounts_receivable": 2500.0,
        },
    )

    # Additional years for 3M to provide plausible distractors
    stmt_3m_2006 = _insert_statement(conn, three_m_id, 2006, "balance_sheet")
    _insert_line_items(
        conn,
        stmt_3m_2006,
        {
            "short_term_debt": 1000.0,
            "long_term_debt": 2553.0,
            "cash_equivalents": 1500.0,
            "marketable_securities": 584.0,
        },
    )

    # ---------- Irrelevant company examples ---------- #
    other_a_id = _insert_company(conn, "Gadgetron")
    stmt_a_2007 = _insert_statement(conn, other_a_id, 2007, "balance_sheet")
    _insert_line_items(
        conn,
        stmt_a_2007,
        {
            "short_term_debt": 500.0,
            "long_term_debt": 800.0,
            "cash_equivalents": 600.0,
            "marketable_securities": 200.0,
        },
    )

    other_b_id = _insert_company(conn, "Acme Corp")
    stmt_b_2007 = _insert_statement(conn, other_b_id, 2007, "balance_sheet")
    _insert_line_items(
        conn,
        stmt_b_2007,
        {
            "short_term_debt": 300.0,
            "long_term_debt": 1200.0,
            "cash_equivalents": 900.0,
            "marketable_securities": 100.0,
        },
    )

    conn.commit()

# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def generate_db(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # Ensure a clean slate
    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_data(conn)


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite DB will be written.",
    )
    args = parser.parse_args()

    generate_db(Path(args.output))
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()