"""tools_augmented.py

Extended toolset that works with the *augmented* synthetic finance database
(created by `synthetic_db_generator_augmented.py`).  Compared with the minimal
version these tools expose lower-level primitives so that an agent has to take
more steps (identify discontinued businesses ➜ pull their individual pretax
losses ➜ aggregate totals ➜ compute year-over-year improvement ➜ convert from
millions to dollars).

The module intentionally provides a couple of distracting helpers (e.g. revenue
figures for active businesses) that are *not* required to answer the target
question.
"""
from __future__ import annotations

import os
import sqlite3
from typing import List, Literal, Union

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as public tools)
# ---------------------------------------------------------------------------
_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Database '{_DB_PATH}' not found. Run the augmented DB generator first."
        )

    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()


def _fetch_one(query: str, params: tuple = ()) -> Union[int, float, str]:
    rows = _fetch_all(query, params)
    if not rows:
        raise ValueError("Query returned no rows – parameters may be invalid.")
    return rows[0][0]


# ---------------------------------------------------------------------------
# Public tool functions (available to the agent)
# ---------------------------------------------------------------------------

def list_businesses(status: Literal["active", "discontinued", "all"] = "all") -> List[str]:
    """Return the business names.  *status* can be "active", "discontinued" or
    "all" (default)."""
    if status == "all":
        rows = _fetch_all("SELECT name FROM businesses;")
    else:
        rows = _fetch_all(
            "SELECT name FROM businesses WHERE status = ?;",
            (status,),
        )
    return [r[0] for r in rows]


def get_metric_millions(
    business_name: str, year: int, metric: Literal["pretax_loss", "revenue"]
) -> float:
    """Return *metric* value (in **millions** of US$) for *business_name* in
    *year*.

    Example
    -------
    >>> get_metric_millions("Termocandelaria", 2001, "pretax_loss")
    12.0
    """
    value = _fetch_one(
        """
        SELECT value_million FROM financial_metrics AS f
        JOIN businesses           AS b ON b.id = f.business_id
        WHERE b.name = ? AND f.year = ? AND f.metric = ?;
        """,
        (business_name, year, metric),
    )
    return float(value)


def million_to_dollar(amount_in_millions: float) -> int:
    """Convert a value given in millions of dollars to its integer dollar
    representation.
    """
    return int(round(amount_in_millions * 1_000_000))


# ------------------------- Distractor (not required) -------------------------

def get_active_revenue_total(year: int) -> float:
    """Return the *aggregate* revenue (in millions) for all **active** businesses
    in *year*.  This is **not** needed for the main task but may mislead an
    inattentive agent."""
    value = _fetch_one(
        """
        SELECT SUM(f.value_million) FROM financial_metrics AS f
        JOIN businesses AS b ON b.id = f.business_id
        WHERE b.status = 'active' AND f.year = ? AND f.metric = 'revenue';
        """,
        (year,),
    )
    return float(value or 0.0)


__all__ = [
    "list_businesses",
    "get_metric_millions",
    "million_to_dollar",
    "get_active_revenue_total",  # distractor
]
