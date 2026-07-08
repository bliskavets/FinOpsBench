import sqlite3
from typing import List, Optional, Tuple

"""
This module exposes a richer (and slightly more confusing) set of tools built
on top of the **augmented** synthetic_finance.db produced by
synthetic_db_generator_augmented.py.

Most tools are small, single-purpose helpers on top of the normalised schema in
order to force an agent to string several of them together to reach the final
answer.
"""

DB_PATH = "synthetic_finance.db"  # expected default path – the tests will make sure it exists.

# ---------------------------------------------------------------------------
# Low-level DB helpers (not exposed to the agent – internal use only)
# ---------------------------------------------------------------------------


def _fetchall(query: str, params: Tuple) -> List[Tuple]:
    """Run a SQL query and return *all* rows as list of tuples."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()


def _fetchone(query: str, params: Tuple) -> Optional[Tuple]:
    """Run a SQL query and return the first row (or None)."""
    rows = _fetchall(query, params)
    return rows[0] if rows else None

# ---------------------------------------------------------------------------
# PUBLIC TOOLS (these are the only functions that an agent is supposed to call)
# ---------------------------------------------------------------------------


def list_investments_by_target(target_company_name: str) -> List[int]:
    """Return **all** investment_id values where the *target* company matches
    the supplied name (exact match).

    The returned list can be empty if no such investments exist.
    """
    rows = _fetchall(
        """
        SELECT inv.investment_id
        FROM investments inv
        JOIN companies tc ON tc.company_id = inv.target_company_id
        WHERE tc.name = ?
        ORDER BY inv.close_date ASC;
        """,
        (target_company_name,),
    )
    return [r[0] for r in rows]


def get_stake_percentage_by_investment(investment_id: int) -> Optional[float]:
    """Return the *stake percentage* associated with the given investment_id.

    If the investment_id is not found, returns None.
    """
    row = _fetchone(
        "SELECT stake_percent FROM investment_stakes WHERE investment_id = ?;",
        (investment_id,),
    )
    return float(row[0]) if row else None


def get_investment_amount(investment_id: int) -> Optional[Tuple[float, str]]:
    """Return a tuple (amount, currency_code) for the given investment.

    Amount is stored as *raw* number exactly as in the database (typically
    millions if currency is USD).
    """
    row = _fetchone(
        "SELECT amount, currency_code FROM investment_amounts WHERE investment_id = ?;",
        (investment_id,),
    )
    if row:
        return float(row[0]), str(row[1])
    return None


def convert_to_usd(amount: float, currency_code: str) -> Optional[float]:
    """Convert a numeric *amount* from the provided currency into USD using the FX
    rates stored in the *currencies* table.

    If the currency code is unknown, returns None.
    """
    row = _fetchone(
        "SELECT fx_to_usd FROM currencies WHERE code = ?;",
        (currency_code.upper(),),
    )
    if row is None:
        return None
    fx = float(row[0])
    return amount * fx


def calculate_total_enterprise_value(price_million_usd: float, stake_percent: float) -> float:
    """Compute the *implied* total enterprise value (TEV) given the price paid for
    a certain equity stake.

    Formula: TEV = price / (stake_percent / 100)
    """
    if stake_percent == 0:
        raise ValueError("Stake percentage cannot be zero.")
    return price_million_usd / (stake_percent / 100.0)

# ---------------------------------------------------------------------------
# Some *distractor* helper tools – they are perfectly valid but not strictly
# required to answer the main question. They might lure the agent to dead ends.
# ---------------------------------------------------------------------------


def list_companies_invested_by(investor_company_name: str) -> List[str]:
    """Return the *names* of all unique companies a given investor has invested
    in (order alphabetically)."""
    rows = _fetchall(
        """
        SELECT DISTINCT tc.name
        FROM investments inv
        JOIN companies ic ON ic.company_id = inv.investor_company_id
        JOIN companies tc ON tc.company_id = inv.target_company_id
        WHERE ic.name = ?
        ORDER BY tc.name ASC;
        """,
        (investor_company_name,),
    )
    return [r[0] for r in rows]


def get_average_stake_percentage_for_investor(investor_company_name: str) -> Optional[float]:
    """Compute the *average* stake percentage across ALL investments a particular
    investor has made. Returns None if the investor has no deals."""
    row = _fetchone(
        """
        SELECT AVG(st.stake_percent)
        FROM investment_stakes st
        JOIN investments inv ON inv.investment_id = st.investment_id
        JOIN companies ic  ON ic.company_id = inv.investor_company_id
        WHERE ic.name = ?;
        """,
        (investor_company_name,),
    )
    return float(row[0]) if row and row[0] is not None else None
