"""Augmented set of tools that allow an agent to retrieve
information from the more elaborate synthetic database built by
`synthetic_db_generator_augmented.py`.

Design principles
-----------------
1.  No function gives blanket SQL access – the API is deliberately narrow.
2.  In order to reach the final answer the agent **must** perform at least
    three hops:
        a. Convert a human‐readable business-segment name into the internal
           *segment_id* used by the DB.
        b. Retrieve the required numerical data (net-sales figures for two
           years).
        c. Obtain the FX uplift percentage expressed relative to the previous
           year’s sales.
   Extra helper utilities are provided so that the *optimal* path is still
   multi-hop but not excessively painful.  Some tools are irrelevant (decoys).

All monetary figures are expressed in **millions of USD** unless stated
otherwise.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed via __all__)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple, db_path: Path) -> Optional[float]:
    """Run *query* expecting a single-column single-row result and return it.
    Returns ``None`` if no row matches."""
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    return None if row is None else row[0]


def _fetch_all(query: str, params: tuple, db_path: Path) -> List[tuple]:
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return rows

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def find_segment_id(segment_name: str, db_path: str = "synthetic_finance.db") -> Optional[int]:
    """Return the internal *segment_id* corresponding to *segment_name*.

    The agent has to translate the human-readable name (e.g. "Performance
    Coatings") into the numeric primary key used elsewhere.  This deliberately
    adds an extra step compared with the minimal environment.
    """
    db_path = Path(db_path)
    return _fetch_one(
        "SELECT segment_id FROM segments WHERE segment_name = ?;",
        (segment_name,),
        db_path,
    )


def get_annual_metric(segment_id: int, year: int, metric: str = "net_sales", *, db_path: str = "synthetic_finance.db") -> Optional[float]:
    """Retrieve *metric* (e.g. "net_sales", "segment_income") for *segment_id*
    in *year*.

    Example usage – obtain 2008 net sales for segment 3::

        sales = get_annual_metric(3, 2008, "net_sales")
    """
    db_path = Path(db_path)
    return _fetch_one(
        """
        SELECT amount_mil
          FROM annual_financials
         WHERE segment_id = ? AND year = ? AND metric = ?;
        """,
        (segment_id, year, metric),
        db_path,
    )


def get_fx_effect_pct(segment_id: int, year: int, effect_basis: str = "prev_year_sales", *, db_path: str = "synthetic_finance.db") -> Optional[float]:
    """Return the FX-translation impact expressed as a **decimal fraction** for
    the given *segment_id* and *year*.

    The *effect_basis* flag specifies how the percentage is defined.  For this
    exercise we care about ``"prev_year_sales"`` (e.g. 0.02 meaning +2 % of
    the *previous* year’s sales).
    """
    db_path = Path(db_path)
    return _fetch_one(
        """
        SELECT pct_effect
          FROM fx_effects
         WHERE segment_id = ? AND year = ? AND effect_basis = ?;
        """,
        (segment_id, year, effect_basis),
        db_path,
    )

# ---------------------------------------------------------------------------
# Convenience helpers – still exposed as tools but not strictly mandatory
# ---------------------------------------------------------------------------

def calculate_absolute_fx(prev_year_sales_mil: float, fx_pct: float) -> float:
    """Utility to convert an FX percentage (relative to prior-year sales)
    into an **absolute** amount in millions.
    """
    return prev_year_sales_mil * fx_pct


def remove_fx_from_reported(reported_sales_mil: float, fx_absolute_mil: float) -> float:
    """Subtract *fx_absolute_mil* from *reported_sales_mil* and return the
    FX-stripped sales value.
    """
    return reported_sales_mil - fx_absolute_mil

# ---------------------------------------------------------------------------
# Decoy / supplementary tools – may look attractive but are not essential
# ---------------------------------------------------------------------------

def list_regions_for_segment(segment_name: str, *, db_path: str = "synthetic_finance.db") -> List[str]:
    """Return a list of geographic regions for which breakdown data exists
    for the supplied *segment_name*.  Purely a distraction for this task."""
    db_path = Path(db_path)
    seg_id = find_segment_id(segment_name, db_path)
    if seg_id is None:
        return []
    rows = _fetch_all(
        "SELECT DISTINCT region FROM regional_breakdown WHERE segment_id = ?;",
        (seg_id,),
        db_path,
    )
    return [r[0] for r in rows]


def get_quarterly_sales(segment_name: str, year: int, quarter: int, *, db_path: str = "synthetic_finance.db") -> Optional[float]:
    """Return sales for *segment_name* in a specific *quarter* of *year*.
    This information is **irrelevant** for solving the FX-adjusted annual
    sales question but can mislead a less disciplined agent."""
    db_path = Path(db_path)
    seg_id = find_segment_id(segment_name, db_path)
    if seg_id is None:
        return None
    return _fetch_one(
        """
        SELECT amount_mil
          FROM quarterly_sales
         WHERE segment_id = ? AND year = ? AND quarter = ?;
        """,
        (seg_id, year, quarter),
        db_path,
    )

# ---------------------------------------------------------------------------
# What we expose to the agent
# ---------------------------------------------------------------------------

__all__ = [
    # Core path tools
    "find_segment_id",
    "get_annual_metric",
    "get_fx_effect_pct",
    "calculate_absolute_fx",
    "remove_fx_from_reported",
    # Distraction helpers
    "list_regions_for_segment",
    "get_quarterly_sales",
]