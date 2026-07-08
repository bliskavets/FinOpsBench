import sqlite3
from typing import List, Dict, Any, Optional

"""
A richer collection of tools built on top of the *augmented* synthetic_finance.db
schema.  The goal is to force an autonomous agent to chain together several
calls in order to recover the two raw numbers that matter (shares issued and
aggregate fair value) and then perform its own reasoning to arrive at the
requested per-share valuation.

Every publicly exposed function below is discoverable by the agent.  No direct
SQL access is possible; the helpers encapsulate all SQL so that the model only
needs to think at the business-logic level.
"""

_DB_PATH = "synthetic_finance.db"  # default path used by the evaluation harness

# ---------------------------------------------------------------------------
# Internal helpers – not visible to the agent
# ---------------------------------------------------------------------------

def _query_all(sql: str, params: tuple = (), db_path: str = _DB_PATH) -> List[tuple]:
    """Execute a SELECT query and return *all* rows as plain tuples."""
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        rows = cur.fetchall()
    return rows


def _query_one(sql: str, params: tuple = (), db_path: str = _DB_PATH) -> Optional[tuple]:
    """Execute a SELECT that should return at most a single row."""
    rows = _query_all(sql, params, db_path=db_path)
    return rows[0] if rows else None

# ---------------------------------------------------------------------------
# Publicly exposed TOOLS (agent-accessible)
# ---------------------------------------------------------------------------

def search_acquisitions_by_keyword(keyword: str, *, db_path: str = _DB_PATH) -> List[Dict[str, Any]]:
    """Return basic details for every acquisition whose *name* contains the keyword.

    Parameters
    ----------
    keyword : str
        Case-insensitive substring to look for inside the acquisition name.

    Returns
    -------
    list of dict
        Each dict contains: {"id", "name", "announce_date", "target_country", "industry"}
    """
    sql = """
        SELECT id, name, announce_date, target_country, industry
        FROM acquisitions
        WHERE LOWER(name) LIKE '%' || LOWER(?) || '%';
    """
    rows = _query_all(sql, (keyword,), db_path=db_path)
    return [
        {
            "id": r[0],
            "name": r[1],
            "announce_date": r[2],
            "target_country": r[3],
            "industry": r[4],
        }
        for r in rows
    ]


def get_share_issuances_for_acquisition(acquisition_id: int, *, db_path: str = _DB_PATH) -> List[Dict[str, Any]]:
    """Return *all* share issuance rows tied to a particular acquisition.

    Useful when the caller still needs to figure out which share class is the
    relevant one.

    Returns
    -------
    list of dict
        Each dict contains: {"share_class", "shares_issued", "fair_value_thousands", "currency"}
    """
    sql = """
        SELECT share_class, shares_issued, fair_value_thousands, currency
        FROM share_issuances
        WHERE acquisition_id = ?;
    """
    rows = _query_all(sql, (acquisition_id,), db_path=db_path)
    return [
        {
            "share_class": r[0],
            "shares_issued": r[1],
            "fair_value_thousands": r[2],
            "currency": r[3],
        }
        for r in rows
    ]


def get_specific_share_issuance(acquisition_id: int, share_class: str, *, db_path: str = _DB_PATH) -> Dict[str, Any]:
    """Fetch a *single* share issuance row matching the acquisition + class.

    Raises
    ------
    ValueError
        If no matching row is found.
    """
    sql = """
        SELECT shares_issued, fair_value_thousands, currency
        FROM share_issuances
        WHERE acquisition_id = ? AND LOWER(share_class) = LOWER(?)
        LIMIT 1;
    """
    row = _query_one(sql, (acquisition_id, share_class), db_path=db_path)
    if row is None:
        raise ValueError("No share issuance found for the specified criteria.")
    return {
        "shares_issued": row[0],
        "fair_value_thousands": row[1],
        "currency": row[2],
    }


def convert_thousands_to_dollars(amount_thousands: float) -> float:
    """Helper to transform a figure *expressed in thousands* of currency units into plain units."""
    return amount_thousands * 1_000


def convert_currency(amount: float, from_currency: str, to_currency: str = "USD", *, db_path: str = _DB_PATH) -> float:
    """Convert an amount from one currency into another using the fx_rates table.

    Currently the table only stores direct rates vs. USD.  If the requested
    conversion path is not supported, the tool raises.
    """
    if from_currency.upper() == to_currency.upper():
        return amount

    # We only handle conversions *into* USD for the purpose of this task.
    if to_currency.upper() != "USD":
        raise ValueError("Only conversions INTO USD are supported by this tool.")

    sql = """
        SELECT usd_rate FROM fx_rates
        WHERE LOWER(currency) = LOWER(?)
        ORDER BY as_of_date DESC LIMIT 1;
    """
    row = _query_one(sql, (from_currency,), db_path=db_path)
    if row is None:
        raise ValueError(f"No FX rate found for currency: {from_currency}")
    usd_rate = row[0]
    return amount * usd_rate


def round_to_single_decimal(value: float) -> float:
    """Round a numeric value to one decimal place."""
    return round(value, 1)
