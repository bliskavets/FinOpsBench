"""tools_augmented.py

High-level helper tools for the *augmented* contractual-obligations database
created by ``synthetic_db_generator_augmented.py``.  The functions purposely
expose only narrowly-scoped views so that an agent must orchestrate several
calls ("multi-hop reasoning") to derive the final answer.

Unlike the baseline tools, this module also introduces *company* awareness and
an explicit time dimension (fiscal periods).  A couple of companies with
plausible-looking—but irrelevant—numbers act as distractors.  The agent can
identify the correct company by matching the narrative available through
``get_company_description`` with the scenario description provided in the
system prompt.

No generic SQL facility is exposed.  Every tool performs a single focused
query, keeping the search space for the LLM manageable while still requiring
composition.
"""

from __future__ import annotations

import sqlite3
from typing import List, Dict, Union

# ---------------------------------------------------------------------------
# Module constants                                                            
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # may be monkey-patched by external code

# A tiny out-of-band dictionary that lets the agent relate the textual
# scenario to the synthetic DB.  Only *Acme Industries* contains the exact
# wording excerpt; the other two entries hold generic boiler-plate.
_COMPANY_DESCRIPTIONS: Dict[str, str] = {
    "Acme Industries": (
        "We summarise our enforceable and legally binding contractual "
        "obligations at September 30, 2018, and the effect these obligations "
        "are expected to have on our liquidity and cash flow in future "
        "periods."  # A concise excerpt of the scenario’s opening sentence.
    ),
    "Globex Corporation": "Global diversified manufacturer of consumer goods.",
    "Initech Limited": "Provider of enterprise software and related services.",
}

# ---------------------------------------------------------------------------
# Internal helpers                                                            
# ---------------------------------------------------------------------------

def _fetch_all(query: str, params: Union[tuple, list] = ()) -> List[tuple]:
    """Run *query* against the DB and return *all* rows as a list."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetch_single(query: str, params: Union[tuple, list] = ()) -> Union[str, float]:
    """Run *query* expecting exactly one row with a single column."""
    rows = _fetch_all(query, params)
    if not rows:
        raise ValueError(f"Query returned no data. SQL = {query!r}, params = {params!r}")
    if len(rows[0]) != 1:
        raise ValueError("Query returned more than one column; helper misuse.")
    return rows[0][0]

# ---------------------------------------------------------------------------
# Public API (tools)                                                          
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return a list of all company names present in the database."""
    rows = _fetch_all("SELECT name FROM companies ORDER BY name")
    return [r[0] for r in rows]


def get_company_description(company_name: str) -> str:
    """Return a short narrative describing *company_name*.

    The data come from a static mapping because they are not central to the
    numeric computations yet are useful for an agent to disambiguate between
    multiple companies in the DB.  If *company_name* is unknown, a
    ``KeyError`` is raised.
    """
    return _COMPANY_DESCRIPTIONS[company_name]


def list_categories(company_name: str) -> List[str]:
    """Return all obligation category names recorded for *company_name*."""
    rows = _fetch_all(
        """
        SELECT DISTINCT c.name
          FROM category_payments  p
          JOIN companies         co ON p.company_id = co.company_id
          JOIN categories        c  ON p.category_id = c.category_id
         WHERE co.name = ?
         ORDER BY c.name
        """,
        (company_name,),
    )
    return [r[0] for r in rows]


def list_periods() -> List[str]:
    """Return the list of fiscal period labels in chronological order."""
    rows = _fetch_all("SELECT label FROM periods ORDER BY sort_index")
    return [r[0] for r in rows]


def get_payment_amount(company_name: str, category_name: str, period_label: str) -> float:
    """Return the payment amount (in millions) for the given triplet.

    A ``ValueError`` is raised if no matching record exists.
    """
    amount = _fetch_single(
        """
        SELECT amount
          FROM category_payments p
          JOIN companies  co ON p.company_id = co.company_id
          JOIN categories c  ON p.category_id = c.category_id
          JOIN periods    pe ON p.period_id   = pe.period_id
         WHERE co.name = ? AND c.name = ? AND pe.label = ?
        """,
        (company_name, category_name, period_label),
    )
    return float(amount)


def get_total_payments_for_category(company_name: str, category_name: str) -> float:
    """Return the *total* amount across **all** periods for the given inputs."""
    total = _fetch_single(
        """
        SELECT SUM(amount)
          FROM category_payments p
          JOIN companies  co ON p.company_id = co.company_id
          JOIN categories c  ON p.category_id = c.category_id
         WHERE co.name = ? AND c.name = ?
        """,
        (company_name, category_name),
    )
    return float(total)


__all__ = [
    "list_companies",
    "get_company_description",
    "list_categories",
    "list_periods",
    "get_payment_amount",
    "get_total_payments_for_category",
]