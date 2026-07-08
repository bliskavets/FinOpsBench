"""Collection of high-level tools the agent can invoke to retrieve
financial information from the synthetic database.  The tools wrap SQL
queries behind descriptive Python functions so that the agent works with
business concepts instead of raw database access.

NOTE:  Every function below is meant to be used as a *tool*.  Therefore
its signature and docstring should be kept simple and self-explanatory so
that an LLM can decide when and how to call it.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (not intended to be called by the agent directly)
# ---------------------------------------------------------------------------

_DB_PATH = Path("synthetic_finance.db")


def _get_conn() -> sqlite3.Connection:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "The synthetic_finance.db database could not be found. Make sure "
            "to run the synthetic_db_generator.py script first."
        )
    # sqlite3 connects in autocommit by default when isolation_level is None.
    return sqlite3.connect(_DB_PATH, isolation_level=None)


# ---------------------------------------------------------------------------
#                                TOOLS
# ---------------------------------------------------------------------------

def get_nol_amount(as_of_date: str, jurisdiction: str) -> float:
    """Return the NOL carry-forward amount (in millions USD) for the
    specified jurisdiction as of the given reporting date.

    Parameters
    ----------
    as_of_date : str
        Reporting date in ISO format, e.g. "2016-06-30".
    jurisdiction : str
        Jurisdiction name (case-insensitive substring match permitted).

    Returns
    -------
    float
        NOL amount in millions of USD.
    """
    query = (
        "SELECT amount_millions FROM nol_carryforwards "
        "WHERE as_of_date = ? AND LOWER(jurisdiction) LIKE LOWER(?) "
        "LIMIT 1;"
    )
    with _get_conn() as conn:
        cur = conn.execute(query, (as_of_date, f"%{jurisdiction}%"))
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No NOL amount found for '{jurisdiction}' on date {as_of_date}."
        )
    return float(row[0])


def list_tax_credit_carryforwards(as_of_date: str, jurisdiction_filter: str = "%") -> List[Tuple[str, float]]:
    """List tax-credit carry-forwards (credit type & amount) valid on the
    specified date. Optionally filter by jurisdiction (substring match).

    Parameters
    ----------
    as_of_date : str
        Reporting date (ISO format).
    jurisdiction_filter : str, optional
        Filter rows whose jurisdiction contains this substring (case-insensitive).
        Defaults to "%" which matches *all* jurisdictions.

    Returns
    -------
    List[Tuple[str, float]]
        Each tuple is (credit_type, amount_millions).
    """
    sql = (
        "SELECT credit_type, amount_millions FROM tax_credit_carryforwards "
        "WHERE as_of_date = ? AND LOWER(jurisdiction) LIKE LOWER(?)"
    )
    with _get_conn() as conn:
        rows = conn.execute(sql, (as_of_date, f"%{jurisdiction_filter}%")).fetchall()
    return [(ct, float(amt)) for ct, amt in rows]


def sum_tax_credits(as_of_date: str, jurisdiction_filter: str = "%") -> float:
    """Return the total amount (in millions) of all tax-credit carry-forwards
    that match the given filters on the specified reporting date.
    """
    credits = list_tax_credit_carryforwards(as_of_date, jurisdiction_filter)
    return sum(amt for _, amt in credits)


# Tools explicitly exposed for the agent.
__all__ = [
    "get_nol_amount",
    "list_tax_credit_carryforwards",
    "sum_tax_credits",
]