"""Augmented tool-set for the synthetic finance database.

These wrappers hide the underlying SQL schema and expose business
concepts the agent can reason about.  Additional helper functions are
included that are *not* required for the ground-truth plan, but may be
helpful (or distracting) for a generic agent.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (NOT intended as tools)
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")


def _connection() -> sqlite3.Connection:  # pragma: no cover – utility only
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "synthetic_finance.db not found – run the augmented DB generator first"
        )
    return sqlite3.connect(_DB_PATH, isolation_level=None)


def _jurisdiction_id(conn: sqlite3.Connection, name_like: str) -> int:
    cur = conn.execute(
        "SELECT id FROM jurisdictions WHERE LOWER(name) LIKE LOWER(?) LIMIT 1;",
        (f"%{name_like}%",),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Jurisdiction matching '{name_like}' not found.")
    return int(row[0])


# ---------------------------------------------------------------------------
#                               TOOL FUNCTIONS
# ---------------------------------------------------------------------------

def get_nol_amount(as_of_date: str, jurisdiction: str) -> float:
    """Return the NOL carry-forward amount (in millions USD) that belongs to
    *jurisdiction* on *as_of_date*.
    """
    with _connection() as conn:
        j_id = _jurisdiction_id(conn, jurisdiction)
        cur = conn.execute(
            """
            SELECT amount_millions
            FROM   nol_carryforwards
            WHERE  jurisdiction_id = ? AND as_of_date = ?
            LIMIT 1;
            """,
            (j_id, as_of_date),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"NOL amount for jurisdiction '{jurisdiction}' on {as_of_date} not found."
        )
    return float(row[0])


def list_all_nols(as_of_date: str) -> List[Tuple[str, float]]:
    """Return a list of (jurisdiction, amount) NOL pairs for the given date."""
    sql = (
        """
        SELECT j.name, n.amount_millions
        FROM   nol_carryforwards n
        JOIN   jurisdictions j ON j.id = n.jurisdiction_id
        WHERE  n.as_of_date = ?;
        """
    )
    with _connection() as conn:
        rows = conn.execute(sql, (as_of_date,)).fetchall()
    return [(name, float(amt)) for name, amt in rows]


def list_tax_credit_carryforwards(
    as_of_date: str, jurisdiction: str | None = None
) -> List[Tuple[str, float]]:
    """Retrieve the tax-credit carry-forwards that satisfy the filters.

    Parameters
    ----------
    as_of_date : str
        Reporting date (ISO-8601).
    jurisdiction : str | None, optional
        If provided, only credits for the jurisdiction whose *name* contains
        this substring (case-insensitive) are returned.  If *None* (default),
        credits for **all** jurisdictions are listed.

    Returns
    -------
    List[Tuple[str, float]]
        Each tuple is (credit_type_name, amount_millions).
    """
    with _connection() as conn:
        if jurisdiction is None:
            sql = (
                """
                SELECT ct.name, t.amount_millions
                FROM   tax_credit_carryforwards t
                JOIN   credit_types      ct ON ct.id = t.credit_type_id
                WHERE  t.as_of_date = ?;
                """
            )
            rows = conn.execute(sql, (as_of_date,)).fetchall()
        else:
            j_id = _jurisdiction_id(conn, jurisdiction)
            sql = (
                """
                SELECT ct.name, t.amount_millions
                FROM   tax_credit_carryforwards t
                JOIN   credit_types      ct ON ct.id = t.credit_type_id
                WHERE  t.as_of_date = ? AND t.jurisdiction_id = ?;
                """
            )
            rows = conn.execute(sql, (as_of_date, j_id)).fetchall()
    return [(ctype, float(amt)) for ctype, amt in rows]


def get_total_tax_credits(as_of_date: str) -> float:
    """Return **the aggregate amount** (in millions) of *all* tax-credit
    carry-forwards that exist as of *as_of_date* across *every* jurisdiction.
    """
    credits = list_tax_credit_carryforwards(as_of_date)
    return sum(amt for _ctype, amt in credits)


def sum_tax_credits_by_jurisdiction(as_of_date: str, jurisdiction: str) -> float:
    """Return the total tax-credit carry-forward amount that belongs to a given
    jurisdiction on the specified date."""
    creds = list_tax_credit_carryforwards(as_of_date, jurisdiction)
    return sum(amt for _ctype, amt in creds)


def list_credit_types(as_of_date: str) -> List[str]:
    """Return a unique list of credit-type names that have balances on the given
    date.  (Mostly a convenience / distractor for generic agents.)"""
    sql = (
        """
        SELECT DISTINCT ct.name
        FROM   tax_credit_carryforwards t
        JOIN   credit_types ct ON ct.id = t.credit_type_id
        WHERE  t.as_of_date = ?;
        """
    )
    with _connection() as conn:
        rows = conn.execute(sql, (as_of_date,)).fetchall()
    return [r[0] for r in rows]


# Tools intended for the agent to see
__all__ = [
    "get_nol_amount",
    "list_all_nols",
    "list_tax_credit_carryforwards",
    "get_total_tax_credits",
    "sum_tax_credits_by_jurisdiction",
    "list_credit_types",
]
