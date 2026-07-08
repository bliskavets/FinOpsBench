"""tools_augmented.py

A richer collection of tool functions that provide *controlled* access to the
augmented synthetic finance database built by ``synthetic_db_generator_augmented.py``.
All SQL is kept internal so the agent must rely on these abstractions.  Several
helper tools are exposed that allow the agent to navigate the data in multiple
steps, encouraging multi-hop reasoning.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Internal helpers (NOT exported)
# ---------------------------------------------------------------------------

_DB_PATH = os.path.join(os.path.dirname(__file__), "synthetic_finance.db")


def _get_ro_conn(path: str = _DB_PATH) -> sqlite3.Connection:
    """Return a *read-only* SQLite connection."""
    uri = f"file:{os.path.abspath(path)}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _fetchall(query: str, params: tuple = ()) -> List[sqlite3.Row]:
    with _get_ro_conn() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        return cur.fetchall()


def _fetchone(query: str, params: tuple = ()) -> Optional[sqlite3.Row]:
    with _get_ro_conn() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        return cur.fetchone()

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------


def list_equity_awards_by_company(company_ticker: str) -> List[str]:
    """Return the names of all equity awards that belong to *company_ticker*.

    This is an exploratory helper that agents can use to discover the exact
    award name they need before requesting valuation details.
    """
    rows = _fetchall(
        """
        SELECT ea.award_name
        FROM equity_award AS ea
        JOIN company       AS c  ON c.id = ea.company_id
        WHERE c.ticker = ?
        ORDER BY ea.award_name;
        """,
        (company_ticker.upper(),),
    )
    return [row["award_name"] for row in rows]



def get_total_fair_value(company_ticker: str, award_name: str, valuation_date: str) -> float:
    """Return *total* fair value (in millions of USD) for a specific valuation.

    Parameters
    ----------
    company_ticker : str
        Ticker of the company that issued the award (e.g. "HFC").
    award_name : str
        Exact name of the equity award (e.g. "Legacy Frontier Performance Share Units").
    valuation_date : str
        Valuation date in ISO format (YYYY-MM-DD).
    """
    row = _fetchone(
        """
        SELECT v.total_fair_value_mm AS total
        FROM valuation            AS v
        JOIN equity_award        AS ea ON ea.id = v.award_id
        JOIN company             AS c  ON c.id  = ea.company_id
        WHERE c.ticker = ?
          AND ea.award_name = ?
          AND v.valuation_date = ?;
        """,
        (company_ticker.upper(), award_name, valuation_date),
    )
    if row is None:
        raise ValueError("No matching valuation found.")
    return float(row["total"])



def list_allocation_components(company_ticker: str, award_name: str, valuation_date: str) -> Dict[str, float]:
    """Return a mapping of *component description* → *amount (millions)* for a
    given valuation.

    This provides a full breakdown so an agent may pick the relevant figure.
    """
    rows = _fetchall(
        """
        SELECT ac.component_desc, va.amount_mm
        FROM valuation_allocation  AS va
        JOIN allocation_component AS ac ON ac.id = va.component_id
        JOIN valuation            AS v  ON v.id = va.valuation_id
        JOIN equity_award         AS ea ON ea.id = v.award_id
        JOIN company              AS c  ON c.id = ea.company_id
        WHERE c.ticker = ?
          AND ea.award_name = ?
          AND v.valuation_date = ?;
        """,
        (company_ticker.upper(), award_name, valuation_date),
    )
    return {row["component_desc"]: float(row["amount_mm"]) for row in rows}



def get_allocation_amount(company_ticker: str, award_name: str, valuation_date: str, component_description: str) -> float:
    """Return the allocation amount (in millions) that matches *component_description*.

    This is a narrower helper for agents that already know which component they
    are interested in (e.g., "Post-merger services").
    """
    row = _fetchone(
        """
        SELECT va.amount_mm
        FROM valuation_allocation  AS va
        JOIN allocation_component AS ac ON ac.id = va.component_id
        JOIN valuation            AS v  ON v.id = va.valuation_id
        JOIN equity_award         AS ea ON ea.id = v.award_id
        JOIN company              AS c  ON c.id = ea.company_id
        WHERE c.ticker = ?
          AND ea.award_name = ?
          AND v.valuation_date = ?
          AND ac.component_desc = ?;
        """,
        (
            company_ticker.upper(),
            award_name,
            valuation_date,
            component_description,
        ),
    )
    if row is None:
        raise ValueError("No matching allocation amount found.")
    return float(row["amount_mm"])



def compute_percentage(part: float, whole: float, precision: int = 1) -> str:
    """Return *part / whole* as a percentage string rounded to *precision* decimals."""
    if whole == 0:
        raise ZeroDivisionError("'whole' must be non-zero.")
    pct = round((part / whole) * 100, precision)
    fmt = f"{{:.{precision}f}}%"
    return fmt.format(pct)


# A handy trap: The following tool returns *percentage points* instead of a
# percentage string.  If the agent picks this tool by mistake, it may output
# the wrong format.

def compute_percentage_points(part: float, whole: float) -> float:
    """Return the numeric percentage value (e.g. 84.9 not '84.9%')."""
    if whole == 0:
        raise ZeroDivisionError("'whole' must be non-zero.")
    return (part / whole) * 100.0


# ---------------------------------------------------------------------------
# What is exposed to the agent
# ---------------------------------------------------------------------------

__all__ = [
    "list_equity_awards_by_company",
    "get_total_fair_value",
    "list_allocation_components",
    "get_allocation_amount",
    "compute_percentage",
    "compute_percentage_points",  # Included intentionally as a distraction
]