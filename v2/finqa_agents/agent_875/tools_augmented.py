import os
import sqlite3
from typing import Dict, List, Literal, Tuple, Optional, Union

"""
Tools Layer (augmented version – step-6)
=======================================
This module exposes a *richer* catalogue of helper functions that sit on top of
``synthetic_finance.db`` (the database produced by
``synthetic_db_generator_augmented.py``).  Nothing here reveals the final
answer; the agent must orchestrate several calls to recover and transform the
underlying data.

Design goals
------------
1.  **Multi-hop reasoning is required.**  Obtaining the numeric answer typically
    involves:
        a. discovering a relevant disclosure category (e.g., the aggregated
           "total" bucket),
        b. fetching its metrics, and
        c. multiplying & rounding.
    A more circuitous—yet still valid—route would be to pull **two** granular
    categories, compute proceeds for each, then add them together.  Both paths
    are viable.

2.  **Decoys are plentiful.**  Functions that expose individual ``option_grants``
    rows or derive weighted-average prices on the fly exist only to distract the
    agent.  They are *not* required for the optimal chain of thought, but a less
    disciplined planner might get lured into them.

Environment variable
--------------------
The SQLite file path is read from ``FINANCE_DB``.  If the variable is not set we
fall back to ``synthetic_finance.db`` in the current working directory.
"""

###############################################################################
# Low-level helpers (not exported)
###############################################################################
_DB_PATH: str = os.environ.get("FINANCE_DB", "synthetic_finance.db")


def _fetch_one(query: str, params: Tuple = ()) -> Tuple:
    """Run a query that must return exactly one row."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Query returned no rows – params=%s" % (params,))
    return row


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# Public tool functions exposed to the agent
###############################################################################

def list_plan_categories() -> List[str]:
    """Return every plan category name stored in *plan_categories* (sorted)."""
    rows = _fetch_all("SELECT name FROM plan_categories ORDER BY name ASC;")
    return [r[0] for r in rows]


def filter_plan_categories(approved: Optional[Literal[0, 1]] = None) -> List[str]:
    """Filter plan categories by *approved* flag.

    approved = 1   → only shareholder-approved plans
               0   → only non-approved plans
               None→ categories where the flag is NULL (e.g., aggregated rows)
    """
    if approved is None:
        rows = _fetch_all("SELECT name FROM plan_categories WHERE approved IS NULL ORDER BY name;")
    else:
        rows = _fetch_all("SELECT name FROM plan_categories WHERE approved = ? ORDER BY name;", (approved,))
    return [r[0] for r in rows]


def get_metrics_snapshot(category: str) -> Dict[str, Union[int, float]]:
    """Retrieve the disclosure metrics (columns a, b, c) for *category*."""
    query = (
        """
        SELECT outstanding_shares, weighted_avg_price, remaining_available
        FROM   plan_metrics pm
        JOIN   plan_categories pc USING (category_id)
        WHERE  pc.name = ?;
        """
    )
    os_shares, wavg_price, remaining = _fetch_one(query, (category,))
    return {
        "outstanding_shares": os_shares,
        "weighted_avg_price": wavg_price,
        "remaining_available": remaining,
    }


def multiply(shares: int, price: float) -> float:
    """Basic arithmetic helper: *shares × price* → dollars (float)."""
    return shares * price


def round_to_dollars(amount: float) -> int:
    """Round *amount* to the nearest whole dollar (standard SEC presentation)."""
    return round(amount)

# ---------------------------------------------------------------------------
# Additional (largely distractor) helpers
# ---------------------------------------------------------------------------

def list_option_grants(category: str, limit: int = 100) -> List[Dict[str, Union[str, int, float]]]:
    """Return up to *limit* rows from *option_grants* for the given category.

    Each element is a dict with keys: grant_date, shares, price.
    Intended as a red herring – aggregating these grants is unnecessary.
    """
    query = (
        """
        SELECT grant_date, shares, price
        FROM   option_grants og
        JOIN   plan_categories pc USING (category_id)
        WHERE  pc.name = ?
        ORDER BY og.grant_id
        LIMIT ?;
        """
    )
    rows = _fetch_all(query, (category, limit))
    return [{"grant_date": r[0], "shares": r[1], "price": r[2]} for r in rows]


def aggregate_grant_metrics(category: str) -> Dict[str, Union[int, float]]:
    """Compute *outstanding_shares* and *weighted_avg_price* directly from the
    individual grant lots for *category*.

    This replicates the disclosure figures but is computationally heavier than
    querying *plan_metrics*.  Provided mostly as a distraction.
    """
    query = (
        """
        SELECT SUM(shares), SUM(shares * price) * 1.0 / SUM(shares)
        FROM   option_grants og
        JOIN   plan_categories pc USING (category_id)
        WHERE  pc.name = ?;
        """
    )
    total_shares, calc_wavg = _fetch_one(query, (category,))
    return {"outstanding_shares": total_shares, "weighted_avg_price": calc_wavg}


def add_dollar_values(amounts: List[float]) -> float:
    """Utility: sum a list of dollar amounts (floats)."""
    return sum(amounts)
