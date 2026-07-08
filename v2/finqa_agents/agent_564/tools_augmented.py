"""tools_augmented.py – Rich tool-set for the augmented synthetic finance DB.

The original (minimal) tools module exposed a single "fetch & compute" path
for the agent.  This augmented version enlarges the surface-area so that an
LLM must stitch together several calls – discovering the proper category,
retrieving the right year-specific amounts, and then performing a numeric
calculation.  Extra helper tools are provided as potential distractors.
All SQL access remains *encapsulated*; the agent cannot run arbitrary
queries.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _fetch_all(sql: str, params: tuple = ()) -> List[Tuple]:
    """Return *all* rows for the given SQL (convenience helper)."""
    with sqlite3.connect(_DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(sql, params)
        return cur.fetchall()


def _fetch_one(sql: str, params: tuple = () ) -> sqlite3.Row:
    """Return the first row for *sql* or raise if none found."""
    rows = _fetch_all(sql, params)
    if not rows:
        raise ValueError("Query returned no results ‑ params=" + str(params))
    return rows[0]

# ---------------------------------------------------------------------------
# Public tool functions – visible to the agent
# ---------------------------------------------------------------------------


def list_fiscal_years() -> List[int]:
    """Return all fiscal years available in the dataset (unordered)."""
    rows = _fetch_all("SELECT year FROM fiscal_years")
    return [int(r[0]) for r in rows]


def search_category(keyword: str) -> List[str]:
    """Search *categories* by *keyword* (case-insensitive).

    The function returns a list of **category codes** whose *code* OR *label*
    contains the supplied keyword.  Use this to discover the canonical code
    that must be passed into other tools such as ``get_accrual_amount``.
    """
    like = f"%{keyword.lower()}%"
    rows = _fetch_all(
        """
        SELECT code
        FROM categories
        WHERE lower(code) LIKE ?
           OR lower(label) LIKE ?
        """,
        (like, like),
    )
    return [r[0] for r in rows]


def get_accrual_amount(year: int, category_code: str) -> float:
    """Return the *amount* from ``accruals`` for (*year*, *category_code*).

    Parameters
    ----------
    year : int
        Fiscal year, e.g. ``2016``.
    category_code : str
        Canonical category code such as ``"interest_and_penalties"``.
    """
    row = _fetch_one(
        """
        SELECT a.amount
        FROM accruals   AS a
        JOIN fiscal_years AS fy  ON fy.id = a.fy_id
        JOIN categories   AS c   ON c.id  = a.category_id
        WHERE fy.year = ?
          AND c.code  = ?
        """,
        (year, category_code),
    )
    return float(row[0])


def calculate_percentage_change(new_value: float, old_value: float, decimals: int = 2) -> float:
    """Compute (new-old)/old * 100 and round *towards zero* to ``decimals``.

    This mirrors the presentation style in many SEC filings (truncated
    rather than banker's rounding).
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when calculating percentage change")
    factor = 10 ** decimals
    raw_pct = (new_value - old_value) / old_value * 100
    return int(raw_pct * factor) / float(factor)

# ---------------------------------------------------------------------------
# Distractor tools (do NOT help answer the question but *look* tempting)
# ---------------------------------------------------------------------------


def get_adjustment_sum(year: int, category_code: str) -> float:
    """Sum of *adj_amount* values from the **adjustments** table.

    A purely *distracting* helper – adjustments are **not needed** to answer
    the current question, yet an agent might erroneously believe they are
    relevant.
    """
    row = _fetch_one(
        """
        SELECT COALESCE(SUM(adj_amount), 0)
        FROM adjustments  AS ad
        JOIN fiscal_years AS fy  ON fy.id = ad.fy_id
        JOIN categories   AS c   ON c.id  = ad.category_id
        WHERE fy.year = ?
          AND c.code  = ?
        """,
        (year, category_code),
    )
    return float(row[0] if row[0] is not None else 0.0)
