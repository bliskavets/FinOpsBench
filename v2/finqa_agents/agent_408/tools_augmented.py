import sqlite3
from typing import List, Optional, Tuple

"""
A richer collection of helper tools that sit on top of the augmented
`synthetic_finance.db` produced by *synthetic_db_generator_augmented.py*.
Each tool is a small, human-readable abstraction that hides the SQL layer from
an LLM agent.  Some tools are directly useful for the target task, whereas
others are only tangentially relevant and may act as distractions.

All numeric values are stored *in millions of USD* – the same unit that
appears in the original scenario description.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal, low-level helpers (not expected to be invoked by the agent)
# ---------------------------------------------------------------------------

def _run_query(query: str, params: Tuple = ()) -> List[Tuple]:
    """Execute a read-only SQL query and return all rows as a list of tuples."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Public tools – START HERE
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return a list with the names of all companies present in the database."""
    rows = _run_query("SELECT name FROM companies ORDER BY name")
    return [r[0] for r in rows]


def search_companies(substring: str) -> List[str]:
    """Return company names that contain the given substring (case-insensitive)."""
    pattern = f"%{substring.lower()}%"
    rows = _run_query(
        "SELECT name FROM companies WHERE LOWER(name) LIKE ? ORDER BY name", (pattern,)
    )
    return [r[0] for r in rows]


def get_company_id(company_name: str) -> Optional[int]:
    """Return the internal identifier for a company, or None if it does not exist."""
    rows = _run_query("SELECT id FROM companies WHERE name = ?", (company_name,))
    return rows[0][0] if rows else None


def get_fiscal_year_id(company_id: int, year: int) -> Optional[int]:
    """Return the row id for the (company, year) pair inside the fiscal_years table."""
    rows = _run_query(
        "SELECT id FROM fiscal_years WHERE company_id = ? AND year = ?", (company_id, year)
    )
    return rows[0][0] if rows else None


def get_balance_item_id(item_name: str) -> Optional[int]:
    """Return the row id for a balance-sheet item (e.g. 'total_debt')."""
    rows = _run_query(
        "SELECT id FROM balance_sheet_items WHERE item_name = ?", (item_name.lower(),)
    )
    return rows[0][0] if rows else None


def fetch_balance_value(fiscal_year_id: int, item_id: int) -> Optional[float]:
    """Return the numeric value for the given (fiscal_year_id, item_id) combination."""
    rows = _run_query(
        """
        SELECT value FROM balance_values
        WHERE fiscal_year_id = ? AND item_id = ?
        """,
        (fiscal_year_id, item_id),
    )
    return rows[0][0] if rows else None


# Convenience wrappers -------------------------------------------------------

def get_total_debt(company_name: str, year: int) -> Optional[float]:
    """Return *total debt* for a specific company and fiscal year."""
    c_id = get_company_id(company_name)
    if c_id is None:
        return None
    fy_id = get_fiscal_year_id(c_id, year)
    if fy_id is None:
        return None
    item_id = get_balance_item_id("total_debt")
    if item_id is None:
        return None
    return fetch_balance_value(fy_id, item_id)


# Generic numeric helper -----------------------------------------------------

def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Compute the percentage change from old_value to new_value."""
    if old_value == 0:
        raise ValueError("old_value cannot be zero when computing percentage change")
    return (new_value - old_value) / old_value * 100.0


# Distraction/decoy tools ----------------------------------------------------

def average_total_debt_across_companies(year: int) -> Optional[float]:
    """Return the mean *total debt* figure across *all* companies for a given year."""
    # This tool is **not** needed for the target task but could look tempting.
    rows = _run_query(
        """
        SELECT AVG(v.value)
        FROM balance_values v
        JOIN fiscal_years fy ON fy.id = v.fiscal_year_id
        JOIN balance_sheet_items bsi ON bsi.id = v.item_id
        WHERE fy.year = ? AND bsi.item_name = 'total_debt'
        """,
        (year,),
    )
    return rows[0][0] if rows and rows[0][0] is not None else None


def list_top_debt_companies(year: int, top_n: int = 3) -> List[Tuple[str, float]]:
    """Return the *top N* companies ranked by total debt for the given fiscal year."""
    rows = _run_query(
        """
        SELECT c.name, v.value AS debt
        FROM balance_values v
        JOIN fiscal_years fy ON fy.id = v.fiscal_year_id
        JOIN companies c ON c.id = fy.company_id
        JOIN balance_sheet_items bsi ON bsi.id = v.item_id
        WHERE fy.year = ? AND bsi.item_name = 'total_debt'
        ORDER BY debt DESC
        LIMIT ?
        """,
        (year, top_n),
    )
    return [(name, debt) for name, debt in rows]
