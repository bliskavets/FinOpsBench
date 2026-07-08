import sqlite3
from typing import List, Optional

"""
Augmented Toolset for interacting with the richer synthetic_finance.db produced by
synthetic_db_generator_augmented.py.

The helper functions are intentionally granular – the agent will often need to
combine several of them (multi-hop reasoning) to arrive at an answer.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple) -> Optional[sqlite3.Row]:
    """Run a query expected to return a single row/column and fetch the first cell."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def _fetch_all(query: str, params: tuple = ()) -> List[sqlite3.Row]:
    """Return all rows for a query (as Row objects allowing name access)."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Publicly exposed tools
# ---------------------------------------------------------------------------


def list_all_companies() -> List[str]:
    """Return a list of all company names stored in the database (alphabetical)."""
    rows = _fetch_all("SELECT name FROM companies ORDER BY name ASC", ())
    return [r[0] for r in rows]


def get_company_id_by_name(name: str) -> Optional[int]:
    """Retrieve the internal ID for the given company name (case sensitive)."""
    return _fetch_one("SELECT id FROM companies WHERE name = ?", (name,))


def list_income_statement_years(company_id: int) -> List[int]:
    """Return the years for which an Income Statement exists for the company."""
    rows = _fetch_all(
        """
        SELECT year
        FROM financial_statements
        WHERE company_id = ? AND statement_type = 'Income Statement'
        ORDER BY year ASC
        """,
        (company_id,),
    )
    return [r[0] for r in rows]


def get_statement_id(company_id: int, year: int, statement_type: str = "Income Statement") -> Optional[int]:
    """Fetch the statement id for a (company, year, statement_type) combination."""
    return _fetch_one(
        """
        SELECT id
        FROM financial_statements
        WHERE company_id = ? AND year = ? AND statement_type = ?
        """,
        (company_id, year, statement_type),
    )


def get_line_item_amount(statement_id: int, line_item_name: str) -> Optional[int]:
    """Return the amount (in millions) for the specified line item within a statement."""
    return _fetch_one(
        """
        SELECT amount_millions
        FROM line_items
        WHERE statement_id = ? AND line_item_name = ?
        """,
        (statement_id, line_item_name),
    )


def calculate_difference(newer_amount: int, older_amount: int) -> int:
    """Simple helper to compute difference between two integers."""
    return newer_amount - older_amount

# ---------------------------------------------------------------------------
# Distraction / additional tools (not needed for the correct plan but realistic)
# ---------------------------------------------------------------------------

def get_operating_income(statement_id: int) -> Optional[int]:
    """Return operating income for a given statement, if present."""
    return get_line_item_amount(statement_id, "Operating income")


def list_statement_line_items(statement_id: int) -> List[str]:
    """Return the list of line-item names available for a statement (alphabetical)."""
    rows = _fetch_all(
        "SELECT line_item_name FROM line_items WHERE statement_id = ? ORDER BY line_item_name ASC",
        (statement_id,),
    )
    return [r[0] for r in rows]
