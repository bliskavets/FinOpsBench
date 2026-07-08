"""
A richer toolset that operates on the *augmented* synthetic_finance.db
created by `synthetic_db_generator_augmented.py`.

The goal of this module is two-fold:
  1. Provide all the abstractions that are strictly needed to arrive at the
     correct answer for the question

         "what is the par value of the redeemed preferred a units , in millions?"

     – but *only* through a multi-step reasoning chain.
  2. Offer several additional, plausible-looking helper utilities that are
     *not* required for the optimal plan so that exploration-based agents may
     follow unproductive branches.

Each public function is a TOOL from the perspective of an LLM agent.  The
implementation hides the underlying SQL so that direct database access is
never exposed.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Dict, Optional

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _fetch_all(query: str, params: tuple = (), db_path: str = DEFAULT_DB_PATH):
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return rows


def _fetch_one(query: str, params: tuple = (), db_path: str = DEFAULT_DB_PATH):
    rows = _fetch_all(query, params, db_path)
    return rows[0] if rows else None

# ---------------------------------------------------------------------------
# PUBLIC TOOLS – these are what an agent can call
# ---------------------------------------------------------------------------

def list_unit_types(db_path: str = DEFAULT_DB_PATH) -> List[str]:
    """Return every *unit_type* that exists in the database, alphabetically
    sorted.  Useful for discovery-style reasoning steps.
    """
    rows = _fetch_all(
        "SELECT unit_type FROM unit_class ORDER BY unit_type ASC;",
        db_path=db_path,
    )
    return [row["unit_type"] for row in rows]


def get_unit_class_id(unit_type: str, db_path: str = DEFAULT_DB_PATH) -> Optional[int]:
    """Translate a *unit_type* label into its internal primary-key id.  Returns
    None if the unit type is unknown.
    """
    row = _fetch_one(
        "SELECT id FROM unit_class WHERE lower(unit_type) = lower(?) LIMIT 1;",
        (unit_type,),
        db_path=db_path,
    )
    return row["id"] if row else None


def list_redemption_event_ids(unit_class_id: int, *, db_path: str = DEFAULT_DB_PATH,
                              start_date: str | None = None,
                              end_date: str | None = None) -> List[int]:
    """Return all *redemption_event* ids associated with the supplied
    *unit_class_id*.

    Optional date filters (inclusive) allow an agent to narrow down the
    time-window of interest.
    """
    clauses = ["unit_class_id = ?"]
    params: List = [unit_class_id]
    if start_date is not None:
        clauses.append("redemption_date >= ?")
        params.append(start_date)
    if end_date is not None:
        clauses.append("redemption_date <= ?")
        params.append(end_date)

    where_sql = " AND ".join(clauses)

    rows = _fetch_all(
        f"""
        SELECT id
          FROM redemption_event
         WHERE {where_sql}
         ORDER BY redemption_date ASC;""",
        tuple(params),
        db_path=db_path,
    )
    return [row["id"] for row in rows]


def get_redemption_event_details(event_id: int, db_path: str = DEFAULT_DB_PATH) -> Dict:
    """Given a *redemption_event* id, return a dict with its attributes:
        {
            "unit_class_id": int,
            "redemption_date": "YYYY-MM-DD",
            "units_redeemed": int,
            "par_value_redeemed_millions": float,
            "redemption_method": str,
        }
    """
    row = _fetch_one(
        """
        SELECT re.unit_class_id,
               re.redemption_date,
               re.units_redeemed,
               re.par_value_redeemed_millions,
               rm.method_desc AS redemption_method
          FROM redemption_event AS re
     LEFT JOIN redemption_method AS rm ON rm.id = re.redemption_method_id
         WHERE re.id = ? LIMIT 1;""",
        (event_id,),
        db_path=db_path,
    )
    if not row:
        raise ValueError(f"redemption_event id {event_id} not found")
    return dict(row)

# ---------------------------------------------------------------------------
# Supplementary / distractor tools (NOT required for the optimal plan)
# ---------------------------------------------------------------------------

def get_par_value_per_unit(unit_type: str, db_path: str = DEFAULT_DB_PATH) -> Optional[float]:
    """Return the *par_value_per_unit_k* (in USD thousands) for the specified
    unit type.  This information is irrelevant to the target question but may
    appear attractive to an uninformed agent.
    """
    row = _fetch_one(
        "SELECT par_value_per_unit_k FROM unit_class WHERE lower(unit_type)=lower(?) LIMIT 1;",
        (unit_type,),
        db_path=db_path,
    )
    return row[0] if row else None


def get_average_redeemed_par_value(category: str, db_path: str = DEFAULT_DB_PATH) -> Optional[float]:
    """Compute the average *par_value_redeemed_millions* for all redemption
    events belonging to unit classes in the specified *category* (e.g.
    "preferred", "downreit").  Included purely as a potential distraction.
    """
    row = _fetch_one(
        """
        SELECT AVG(re.par_value_redeemed_millions)
          FROM redemption_event AS re
          JOIN unit_class AS uc ON uc.id = re.unit_class_id
         WHERE lower(uc.category) = lower(?);""",
        (category,),
        db_path=db_path,
    )
    return row[0] if row and row[0] is not None else None


__all__ = [
    "list_unit_types",
    "get_unit_class_id",
    "list_redemption_event_ids",
    "get_redemption_event_details",
    # distractors
    "get_par_value_per_unit",
    "get_average_redeemed_par_value",
]