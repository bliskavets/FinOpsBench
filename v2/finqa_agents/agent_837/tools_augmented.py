"""tools_augmented.py – Extended toolset built on top of the *augmented* synthetic_finance.db

All tools are *pure* helper functions that hide the underlying SQL layer from a language-model
agent.  Each tool is deliberately made rather small so that the agent needs to compose several of
them in order to compute more sophisticated outputs (multi-hop reasoning).

IMPORTANT
---------
* The database file location is obtained from the environment variable `FINANCE_DB_PATH`.  If that
  variable is not set, we fall back to the default `synthetic_finance.db` in the current working
  directory.
* No direct SQL access tool is exposed – only carefully designed abstractions.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

DB_PATH: str = os.environ.get("FINANCE_DB_PATH", "synthetic_finance.db")


def _ensure_db_exists() -> None:
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"SQLite database not found at '{DB_PATH}'. Make sure the synthetic DB was generated first."
        )


def _fetch_all_rows(query: str, params: Tuple | List | None = None) -> List[Tuple]:
    _ensure_db_exists()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params or ())
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Public tools (EXPOSED to the agent)
# ---------------------------------------------------------------------------

def list_all_acquired_companies() -> List[str]:
    """Return an alphabetically-sorted list with the names of every company in the *acquisitions* table."""
    rows = _fetch_all_rows("SELECT company_name FROM acquisitions ORDER BY LOWER(company_name)")
    return [r[0] for r in rows]


def list_reporting_units_for_company(company_name: str) -> List[str]:
    """Return the reporting units that received goodwill allocations for *company_name*."""
    query = (
        """
        SELECT ru.unit_name
        FROM goodwill_allocations ga
        JOIN acquisitions   ac ON ac.id = ga.acquisition_id
        JOIN reporting_units ru ON ru.id = ga.reporting_unit_id
        WHERE LOWER(ac.company_name) = LOWER(?)
        ORDER BY LOWER(ru.unit_name)
        """
    )
    rows = _fetch_all_rows(query, (company_name,))
    return [r[0] for r in rows]


def get_goodwill_allocations_for_company(company_name: str) -> Dict[str, int]:
    """Return a mapping {reporting_unit_name: amount} for the given *company_name*."""
    query = (
        """
        SELECT ru.unit_name, ga.amount
        FROM goodwill_allocations ga
        JOIN acquisitions   ac ON ac.id = ga.acquisition_id
        JOIN reporting_units ru ON ru.id = ga.reporting_unit_id
        WHERE LOWER(ac.company_name) = LOWER(?)
        """
    )
    rows = _fetch_all_rows(query, (company_name,))
    return {unit: int(amount) for unit, amount in rows}


def sum_amounts(amounts: List[int]) -> int:
    """Return the arithmetic sum of a list of integer *amounts*.  Empty list ⇒ 0."""
    return sum(amounts)


def calculate_absolute_difference(a: int, b: int) -> int:
    """Return |a − b|."""
    return abs(a - b)

# ---------------------------------------------------------------------------
# "Distractor" / supplementary tools (not needed for the optimal plan but
# available to make the action-space richer).
# ---------------------------------------------------------------------------

def get_total_goodwill_for_segment(segment_name: str) -> int:
    """Return the total goodwill (across ALL acquisitions) allocated to a given *segment*.
    This is **not** needed for the main task but may look tempting to try.
    """
    query = (
        """
        SELECT SUM(ga.amount)
        FROM goodwill_allocations ga
        JOIN reporting_units ru ON ru.id = ga.reporting_unit_id
        WHERE LOWER(ru.segment_name) = LOWER(?)
        """
    )
    rows = _fetch_all_rows(query, (segment_name,))
    total = rows[0][0]
    return int(total) if total is not None else 0


def list_all_reporting_units() -> List[str]:
    """Return the names of every reporting unit present in the DB."""
    rows = _fetch_all_rows("SELECT unit_name FROM reporting_units ORDER BY LOWER(unit_name)")
    return [r[0] for r in rows]
