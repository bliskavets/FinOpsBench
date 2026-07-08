"""
Tools – Augmented Edition (Step 6)
==================================
A richer collection of helper functions that sit **on top** of the augmented
`synthetic_finance.db` produced in *Step 5*.  These helpers purposefully chop
access to the underlying database into several small, composable operations so
that an agent must perform a *multi-hop* reasoning chain to reach the final
answer.

The minimal chain that leads to the solution for

    "What portion of the IPO net proceeds was used for redemptions of class B
     and class C (series I) common stock on March 2008?"

could look like:

    1. ipo_id = get_company_ipo_id("Visa Inc.")
    2. net   = get_ipo_net_proceeds_billion(ipo_id)
    3. ids   = find_redemption_ids(
                 ipo_id,
                 start_date="2008-03-01",
                 end_date="2008-03-31",
                 share_class=None  # no filter, we will post-filter
               )
    4. Iterate over *ids* and call get_redemption_cash_outflow_billion(id)
       keeping only those whose (share_class, series) ∈ { ("B", None),
                                                         ("C", "I") }
    5. total_outflow = abs(sum(collected_amounts))
    6. pct = calculate_percentage(total_outflow, net)

Several extra utilities are exposed as red-herrings (e.g. escrow funding or
arbitrary misc transactions) so that an uninformed agent might take a wrong
turn.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Optional

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _db_path() -> str:
    """Return absolute path to the *augmented* synthetic_finance.db file."""
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, "synthetic_finance.db")


def _query(sql: str, params: tuple = ()) -> List[tuple]:
    con = sqlite3.connect(_db_path())
    cur = con.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    con.close()
    return rows

# ---------------------------------------------------------------------------
# Core tools – required for the correct plan
# ---------------------------------------------------------------------------

def get_company_ipo_id(company: str) -> int:
    """Return the `ipo_id` for *company*.

    Raises RuntimeError if the company has no IPO row.
    """
    rows = _query("SELECT ipo_id FROM ipo WHERE company = ? LIMIT 1", (company,))
    if not rows:
        raise RuntimeError(f"No IPO record found for company '{company}'.")
    return int(rows[0][0])


def get_ipo_net_proceeds_billion(ipo_id: int) -> float:
    """Fetch the net proceeds (in billions USD) for the IPO referenced by
    *ipo_id*.
    """
    rows = _query(
        "SELECT net_proceeds_billion FROM ipo WHERE ipo_id = ? LIMIT 1", (ipo_id,)
    )
    if not rows:
        raise RuntimeError(f"IPO id {ipo_id} not found.")
    return float(rows[0][0])


def find_redemption_ids(
    ipo_id: int,
    *,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    share_class: Optional[str] = None,
    series: Optional[str] = None,
) -> List[int]:
    """Return a list of redemption_id values that satisfy the supplied
    filters.  Parameters can be *None* to indicate no restriction.

    Dates should be provided as ISO strings YYYY-MM-DD.
    """
    clauses = ["ipo_id = ?"]
    params: List = [ipo_id]

    if start_date is not None:
        clauses.append("redemption_date >= ?")
        params.append(start_date)
    if end_date is not None:
        clauses.append("redemption_date <= ?")
        params.append(end_date)
    if share_class is not None:
        clauses.append("share_class = ?")
        params.append(share_class)
    if series is not None:
        clauses.append("series = ?")
        params.append(series)

    sql = "SELECT redemption_id FROM redemptions WHERE " + " AND ".join(clauses)
    return [int(row[0]) for row in _query(sql, tuple(params))]


def get_redemption_meta(redemption_id: int) -> dict:
    """Return metadata for a redemption row as a dict.
    Keys: redemption_id, share_class, series, redemption_date,
          cash_outflow_billion (float)
    """
    rows = _query(
        """
        SELECT redemption_id, share_class, series, redemption_date, cash_outflow_billion
          FROM redemptions
         WHERE redemption_id = ?
         LIMIT 1
        """,
        (redemption_id,),
    )
    if not rows:
        raise RuntimeError(f"Redemption id {redemption_id} not found.")
    rid, cls, ser, rdate, cash = rows[0]
    return {
        "redemption_id": int(rid),
        "share_class": cls,
        "series": ser,
        "redemption_date": rdate,
        "cash_outflow_billion": float(cash),
    }


def get_redemption_cash_outflow_billion(redemption_id: int) -> float:
    """Shortcut: return only the cash_outflow_billion column (may be negative)."""
    meta = get_redemption_meta(redemption_id)
    return meta["cash_outflow_billion"]


# ---------------------------------------------------------------------------
# Simple arithmetic helpers
# ---------------------------------------------------------------------------

def sum_amounts(amounts: List[float]) -> float:
    """Return the arithmetic sum of a list of floats."""
    return float(sum(amounts))


def calculate_percentage(part: float, whole: float, precision: int = 1) -> str:
    """Compute |part| / |whole| * 100 and return a string like "70.2%"."""
    if whole == 0:
        raise ZeroDivisionError("Cannot divide by zero in percentage calculation.")
    pct = abs(part) / abs(whole) * 100.0
    return f"{round(pct, precision)}%"

# ---------------------------------------------------------------------------
# Extra / decoy tools (not required for correct answer)
# ---------------------------------------------------------------------------

def get_escrow_funding_amount_billion(ipo_id: int) -> float:
    """Return the (possibly negative) escrow funding amount for an IPO.
    Raises if more than one escrow funding row exists – this is only a demo.
    """
    rows = _query(
        "SELECT amount_billion FROM escrow_funding WHERE ipo_id = ?", (ipo_id,)
    )
    if not rows:
        raise RuntimeError("No escrow funding found – perhaps irrelevant? 😉")
    if len(rows) > 1:
        raise RuntimeError("Multiple escrow funding rows found; disambiguation required.")
    return float(rows[0][0])


def get_misc_transaction_total(year: int) -> float:
    """Return the sum of *all* misc transaction amounts for *year* (noise)."""
    year_prefix = f"{year:04d}-"
    rows = _query(
        "SELECT amount_billion FROM misc_transactions WHERE txn_date LIKE ?",
        (year_prefix + "%",),
    )
    return float(sum(row[0] for row in rows))
