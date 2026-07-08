import os
import sqlite3
from typing import List, Tuple, Dict

"""
Tools for interacting with the augmented synthetic finance database.  All helper
functions hide SQL details so that an agent works with business-level concepts
(company, lease type, year offset) rather than raw SQL.

The database schema (see synthetic_db_generator_augmented.py) is summarised here
for convenience:
    companies(company_id, name)
    lease_contracts(lease_id, company_id, lease_type, inception_fiscal_year)
    lease_payments(payment_id, lease_id, year_offset, amount_usd)

Noise tables (pension_expense, legal_reserves, …) are deliberately ignored by
these core tools but remain accessible via other, distractor helpers further
below.
"""
# ---------------------------------------------------------------------------
# Configuration & helpers
# ---------------------------------------------------------------------------
DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run *query* and return all rows as a list of tuples."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Main business-oriented tools the agent is expected to use
# ---------------------------------------------------------------------------

def get_company_id_by_name(company_name: str) -> int:
    """Return the primary-key *company_id* for the given *company_name*."""
    rows = _fetchall(
        "SELECT company_id FROM companies WHERE name = ?", (company_name,)
    )
    if not rows:
        raise ValueError(f"Company not found: {company_name}")
    return int(rows[0][0])

def list_lease_ids(company_id: int, lease_type: str = "operating") -> List[int]:
    """List IDs of all leases of *lease_type* for *company_id*."""
    rows = _fetchall(
        """
        SELECT lease_id FROM lease_contracts
        WHERE company_id = ? AND lease_type = ?
        """,
        (company_id, lease_type),
    )
    return [int(r[0]) for r in rows]

def get_lease_payment_amount(lease_id: int, year_offset: int) -> int:
    """Return the *amount_usd* for the specified lease/year_offset pair."""
    rows = _fetchall(
        """
        SELECT amount_usd FROM lease_payments
        WHERE lease_id = ? AND year_offset = ?
        """,
        (lease_id, year_offset),
    )
    if not rows:
        raise ValueError(
            f"No payment found for lease {lease_id} with offset {year_offset}"
        )
    return int(rows[0][0])

# Convenience aggregation helpers ------------------------------------------------

def get_all_payments_for_lease(lease_id: int) -> Dict[int, int]:
    """Return a mapping {year_offset → amount_usd} for *lease_id*."""
    rows = _fetchall(
        "SELECT year_offset, amount_usd FROM lease_payments WHERE lease_id = ?",
        (lease_id,),
    )
    return {int(off): int(val) for off, val in rows}

# ---------------------------------------------------------------------------
# Distractor / noise tools – not required for the correct solution
# ---------------------------------------------------------------------------

def get_total_pension_expense(company_id: int) -> int:
    """Sum of pension expenses across all years for *company_id*."""
    rows = _fetchall(
        "SELECT SUM(expense_usd) FROM pension_expense WHERE company_id = ?",
        (company_id,),
    )
    return int(rows[0][0] or 0)

def get_legal_reserve_by_type(company_id: int, claim_type: str) -> int:
    """Return reserved amount for a specific *claim_type* (e.g. 'patent')."""
    rows = _fetchall(
        """
        SELECT reserve_usd FROM legal_reserves
        WHERE company_id = ? AND claim_type = ?
        """,
        (company_id, claim_type),
    )
    return int(rows[0][0]) if rows else 0

__all__ = [
    # Core tools
    "get_company_id_by_name",
    "list_lease_ids",
    "get_lease_payment_amount",
    "get_all_payments_for_lease",
    # Noise tools
    "get_total_pension_expense",
    "get_legal_reserve_by_type",
]