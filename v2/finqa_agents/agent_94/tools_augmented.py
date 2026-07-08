import os
import sqlite3
from typing import List, Optional, Tuple

"""
------------------------------------------------------------------------------
 tools_augmented.py – Richer *toolkit* for the augmented synthetic database
------------------------------------------------------------------------------
All functions in this file act as callable **tools** for an agent.  They expose
small, well-defined pieces of information that can be chained together to solve
queries about the loans contained in *synthetic_finance.db* (built by
`synthetic_db_generator_augmented.py`).

The most direct path to the target answer looks like this:
  1. use   locate_loan_code_by_keywords()          → loan_code (e.g. "TL2015")
  2. use   fetch_principal_value_and_unit()        → (1900.0, "million")
  3. use   convert_amount_to_billions()            → 1.9  (billions)
  4. use   fetch_installment_percentage()          → 1.25 (percent)
  5. use   compute_installment_cash_amount()       → 0.02375 ≈ 0.024 (billions)

Several additional tools are provided that are *not* required for the optimal
plan; they exist purely to increase the branching factor and make the
environment more challenging.
------------------------------------------------------------------------------
"""

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# -----------------------------------------------------------------------------
# Internal helper – read-only connection
# -----------------------------------------------------------------------------

def _connect_ro() -> sqlite3.Connection:
    uri = f"file:{os.path.abspath(_DB_PATH)}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# -----------------------------------------------------------------------------
# TOOL 1 : Locate loan codes by fuzzy keyword search and optional start-year
# -----------------------------------------------------------------------------

def locate_loan_code_by_keywords(keyword: str, start_year: Optional[int] = None) -> List[str]:
    """Return a list of *loan_code* strings whose *name* contains the supplied
    **keyword** (case-insensitive).  If *start_year* is provided, only loans
    whose *start_year* equals that value are returned.

    This tool is intentionally broad: it may yield several loan codes, forcing
    an agent to disambiguate in subsequent calls.
    """
    query = "SELECT code FROM loans WHERE LOWER(name) LIKE '%' || LOWER(?) || '%'"
    params = [keyword]
    if start_year is not None:
        query += " AND start_year = ?"
        params.append(start_year)

    with _connect_ro() as conn:
        cur = conn.execute(query, params)
        return [row[0] for row in cur.fetchall()]


# -----------------------------------------------------------------------------
# TOOL 2 : Fetch principal raw value *and* its unit (thousand/million/billion)
# -----------------------------------------------------------------------------

def fetch_principal_value_and_unit(loan_code: str) -> Optional[Tuple[float, str]]:
    """Given a *loan_code*, return a tuple *(amount, unit)* from the
    *loan_principal* table.  *unit* will be one of "thousand", "million", or
    "billion".  Returns *None* if the loan has no principal row recorded.
    """
    with _connect_ro() as conn:
        cur = conn.execute(
            "SELECT amount, unit FROM loan_principal WHERE loan_code = ?",
            (loan_code,),
        )
        row = cur.fetchone()
        return (float(row[0]), row[1]) if row else None


# -----------------------------------------------------------------------------
# TOOL 3 : Convert amount from its stored unit into *billions*
# -----------------------------------------------------------------------------

def convert_amount_to_billions(amount: float, unit: str) -> float:
    """Convert *(amount, unit)* into billions of USD.

    Mapping:
        thousand → amount / 1_000_000
        million  → amount / 1_000
        billion  → amount (no change)
    """
    unit_lower = unit.lower()
    if unit_lower == "thousand":
        return amount / 1_000_000.0
    if unit_lower == "million":
        return amount / 1_000.0
    if unit_lower == "billion":
        return amount
    raise ValueError(f"Unrecognised unit '{unit}'.")


# -----------------------------------------------------------------------------
# TOOL 4 : Retrieve the percentage for any installment number
# -----------------------------------------------------------------------------

def fetch_installment_percentage(loan_code: str, installment_no: int = 1) -> Optional[float]:
    """Return the *percentage* field for a given installment number of *loan_code*.
    If the row does not exist, *None* is returned.
    """
    with _connect_ro() as conn:
        cur = conn.execute(
            "SELECT percentage FROM installment_schedule WHERE loan_code = ? AND installment_no = ?",
            (loan_code, installment_no),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None


# -----------------------------------------------------------------------------
# TOOL 5 : Compute cash amount of an installment (in billions)
# -----------------------------------------------------------------------------

def compute_installment_cash_amount(principal_billion: float, percentage: float) -> float:
    """Return *principal_billion × percentage / 100* (value in billions)."""
    return principal_billion * (percentage / 100.0)


# -----------------------------------------------------------------------------
# ---------   "Distractor" tools (not required for correct solution)   ---------
# -----------------------------------------------------------------------------


def list_all_interest_margins(loan_code: str) -> List[Tuple[str, float]]:
    """Return a list of *(rate_type, margin)* pairs from the *interest_rates*
    table for *loan_code*.  Useful for questions about pricing, but irrelevant
    to the installment-amount calculation.
    """
    with _connect_ro() as conn:
        cur = conn.execute(
            "SELECT rate_type, margin FROM interest_rates WHERE loan_code = ?",
            (loan_code,),
        )
        return [(row[0], float(row[1])) for row in cur.fetchall()]


def get_installment_due_date(loan_code: str, installment_no: int) -> Optional[str]:
    """Return the *due_date* string (ISO-8601) for the specified installment.
    Serves purely as extra information; not necessary for computing cash amount.
    """
    with _connect_ro() as conn:
        cur = conn.execute(
            "SELECT due_date FROM installment_schedule WHERE loan_code = ? AND installment_no = ?",
            (loan_code, installment_no),
        )
        row = cur.fetchone()
        return row[0] if row else None


# -----------------------------------------------------------------------------
# Expose public symbol list so smol-agents can auto-discover the tools.
# -----------------------------------------------------------------------------
__all__ = [
    "locate_loan_code_by_keywords",
    "fetch_principal_value_and_unit",
    "convert_amount_to_billions",
    "fetch_installment_percentage",
    "compute_installment_cash_amount",
    # Distractors
    "list_all_interest_margins",
    "get_installment_due_date",
]
