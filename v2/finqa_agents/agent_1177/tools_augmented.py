import os
import sqlite3
from typing import Optional, List

# -----------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# -----------------------------------------------------------------------------
_DEFAULT_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a connection to the local SQLite database (read-only)."""
    path = db_path or _DEFAULT_DB_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Database file '{path}' not found – be sure to run the DB generator first."
        )
    # isolation_level=None makes the connection read-only for our purposes
    return sqlite3.connect(path, isolation_level=None)


# -----------------------------------------------------------------------------
#                             TOOL DEFINITIONS
# -----------------------------------------------------------------------------
# Each function below is intended to be callable by an LLM agent.  Keep I/O
# surface small and deterministic.
# -----------------------------------------------------------------------------

def get_company_id(company_name: str) -> int:
    """
    Return the numeric *company_id* that corresponds to a given *company_name*.
    The comparison is case-insensitive.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT company_id FROM companies WHERE LOWER(company_name)=LOWER(?)",
            (company_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No company found with name '{company_name}'.")
        return int(row[0])


def get_category_id(category_name: str) -> int:
    """
    Return the numeric *category_id* for a given earnings category name.
    Case-insensitive lookup.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT category_id FROM earnings_categories WHERE LOWER(category_name)=LOWER(?)",
            (category_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No earnings category found with name '{category_name}'.")
        return int(row[0])


def get_earnings_amount(company_name: str, year: int, category_name: str) -> float:
    """
    Retrieve the *amount* (in millions) that *company_name* recognised in a
    specific *category_name* for the given *year*.

    This function is effectively a three-hop wrapper over the underlying DB and
    is often used together with *get_company_id* and *get_category_id*.
    """
    with _get_connection() as conn:
        company_id = get_company_id(company_name)
        category_id = get_category_id(category_name)
        cur = conn.execute(
            """
            SELECT amount
            FROM earnings
            WHERE company_id=? AND year=? AND category_id=?
            """,
            (company_id, year, category_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No earnings record for company '{company_name}', year {year}, category '{category_name}'."
            )
        return float(row[0])


def list_all_earnings_categories() -> List[str]:
    """
    Return a list of all category names that exist in the *earnings_categories*
    reference table.  Useful for exploration, yet not directly required for the
    target question.
    """
    with _get_connection() as conn:
        cur = conn.execute("SELECT category_name FROM earnings_categories ORDER BY category_name")
        return [row[0] for row in cur.fetchall()]


def list_company_names() -> List[str]:
    """Return all company names present in the synthetic dataset."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT company_name FROM companies ORDER BY company_name")
        return [row[0] for row in cur.fetchall()]


def get_total_stock_comp(company_name: str, year: int) -> float:
    """
    Return the *total* stock-based compensation cost recognised by
    *company_name* during *year* (aggregated across all cost centres).
    """
    with _get_connection() as conn:
        company_id = get_company_id(company_name)
        cur = conn.execute(
            """
            SELECT total_cost
            FROM v_total_stock_comp
            WHERE company_id=? AND year=?
            """,
            (company_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No aggregated stock compensation cost for company '{company_name}' in {year}."
            )
        return float(row[0])


def compare_amounts_is_first_greater(first_amount: float, second_amount: float) -> bool:
    """
    Simple utility that returns *True* if *first_amount* is strictly greater than
    *second_amount*.
    """
    return first_amount > second_amount

# -----------------------------------------------------------------------------
#        Additional (non-essential) exploratory / potentially misleading tools
# -----------------------------------------------------------------------------

def get_raw_stock_comp_records(company_name: str, year: int):
    """
    Return a list of tuples *(cost_center_name, cost)* that constitute the raw
    breakdown of stock-based compensation cost for *company_name* in *year*.
    Primarily helpful for debugging or tempting the agent to take a longer path.
    """
    with _get_connection() as conn:
        company_id = get_company_id(company_name)
        cur = conn.execute(
            """
            SELECT cc.cost_center_name, sc.cost
            FROM stock_compensation sc
            JOIN cost_centers cc ON cc.cost_center_id = sc.cost_center_id
            WHERE sc.company_id=? AND sc.year=?
            """,
            (company_id, year),
        )
        return cur.fetchall()
