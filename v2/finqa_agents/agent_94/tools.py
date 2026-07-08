import os
import sqlite3
from typing import Optional

# -----------------------------------------------------------------------------
# tools.py — Abstractions on top of the SQLite database produced by
# synthetic_db_generator.py.  Each function is a *tool* that the agent can call
# through the smol-agents ToolCallingAgent interface.  No tool reveals the
# entire database; instead, every tool returns only the specific piece of
# information described in its docstring.
# -----------------------------------------------------------------------------
# All tools assume the database file lives at the path supplied by the
# SYNTHETIC_FINANCE_DB environment variable.  If the variable is not set, the
# default name "synthetic_finance.db" in the current working directory is used.
# -----------------------------------------------------------------------------

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# -----------------------------------------------------------------------------
# Internal utility (not exposed as a tool): create a read-only DB connection.
# -----------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    # Open the database in read-only mode for safety; URI mode is used.
    uri_path = f"file:{os.path.abspath(_DB_PATH)}?mode=ro"
    return sqlite3.connect(uri_path, uri=True)


# -----------------------------------------------------------------------------
# TOOL 1
# -----------------------------------------------------------------------------

def get_loan_id_by_name_year(name_keyword: str, year: int) -> Optional[int]:
    """Search the *loan_facilities* table for a row whose `facility_name`
    contains `name_keyword` (case-insensitive) and whose `facility_year`
    equals `year`.  If found, return the internal *loan_id* (integer primary
    key).  Return *None* if no matching loan exists.

    Example usage:
        loan_id = get_loan_id_by_name_year("term loan", 2015)
    """
    with _get_connection() as conn:
        cursor = conn.execute(
            """
            SELECT id FROM loan_facilities
             WHERE LOWER(facility_name) LIKE '%' || LOWER(?) || '%'
               AND facility_year = ?
            """,
            (name_keyword, year),
        )
        row = cursor.fetchone()
        return row[0] if row else None


# -----------------------------------------------------------------------------
# TOOL 2
# -----------------------------------------------------------------------------

def get_principal_in_billions(loan_id: int) -> Optional[float]:
    """Given a *loan_id*, return the principal amount (in billions of USD) for
    that loan from the *loan_facilities* table.  Returns *None* if the loan_id
    does not exist.
    """
    with _get_connection() as conn:
        cursor = conn.execute(
            "SELECT principal_billion FROM loan_facilities WHERE id = ?", (loan_id,)
        )
        row = cursor.fetchone()
        return float(row[0]) if row else None


# -----------------------------------------------------------------------------
# TOOL 3
# -----------------------------------------------------------------------------

def get_first_installment_percentage(loan_id: int) -> Optional[float]:
    """Return the *percentage* (as a float, e.g. 1.25) associated with the first
    installment of the specified loan.  The first installment is identified by
    the smallest `installment_order` value (i.e. 1).  Returns *None* if not
    found.
    """
    with _get_connection() as conn:
        cursor = conn.execute(
            """
            SELECT percentage FROM loan_installments
             WHERE loan_id = ? AND installment_order = 1
            """,
            (loan_id,),
        )
        row = cursor.fetchone()
        return float(row[0]) if row else None


# -----------------------------------------------------------------------------
# TOOL 4 (pure Python — no DB)
# -----------------------------------------------------------------------------

def calculate_installment_amount(principal_billion: float, percentage: float) -> float:
    """Compute the cash amount (in billions of USD) represented by *percentage*
    percent of *principal_billion*.

    Formula:  amount = principal_billion × (percentage / 100)
    """
    return principal_billion * (percentage / 100.0)


# -----------------------------------------------------------------------------
# The list of exported callables for smol-agents auto-discovery.
# -----------------------------------------------------------------------------
__all__ = [
    "get_loan_id_by_name_year",
    "get_principal_in_billions",
    "get_first_installment_percentage",
    "calculate_installment_amount",
]