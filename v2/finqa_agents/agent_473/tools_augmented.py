"""tools_augmented.py

An *augmented* set of helper functions ("tools") that wrap the more complex
synthetic database produced by `synthetic_db_generator_augmented.py`.  They
expose business-level operations while hiding SQL details from the agent.

Only a subset of these tools is required to solve the Technoguide percentage
question, yet several extra helpers are provided to enlarge the search space
and make the environment less trivial.
"""

from typing import List, Dict, Any
import sqlite3

_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helpers (not exported)                                           |
# ---------------------------------------------------------------------------


def _connect():
    """Open a *read-only* SQLite connection to the synthetic DB."""
    # SQLite does not support true read-only mode easily without URI tricks,
    # but agents will not have direct access to the handle anyway.
    return sqlite3.connect(_DB_PATH)


def _fetch_one_dict(query: str, params: tuple) -> Dict[str, Any]:
    with _connect() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return dict(row) if row else {}


def _fetch_all_dict(query: str, params: tuple = ()) -> List[Dict[str, Any]]:
    with _connect() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        return [dict(r) for r in cur.fetchall()]

# ---------------------------------------------------------------------------
# Public tools                                                               |
# ---------------------------------------------------------------------------


def search_corporate_actions(keyword: str) -> List[Dict[str, Any]]:
    """Return meta-data for **all** corporate actions whose description contains
    the provided *keyword* (case-insensitive).

    Each element in the returned list has the schema::
        {
            "id": <int>,
            "action_date": <ISO date str>,
            "description": <str>
        }
    """
    return _fetch_all_dict(
        """
        SELECT id, action_date, description
        FROM   corporate_actions
        WHERE  LOWER(description) LIKE '%' || LOWER(?) || '%'
        ORDER  BY action_date
        """,
        (keyword,),
    )


def get_share_change_by_action(action_id: int) -> int:
    """Return the *net* change in shares outstanding associated with a single
    corporate action (positive for issuance, negative for buybacks)."""
    row = _fetch_one_dict(
        "SELECT COALESCE(SUM(shares_outstanding_delta), 0) AS delta FROM share_changes WHERE corporate_action_id = ?",
        (action_id,),
    )
    return int(row.get("delta", 0))


def get_financial_report(year: int, quarter: int = 4) -> Dict[str, Any]:
    """Return the specified quarterly financial report.  Defaults to **Q4** –
    the year-end period for most issuers.

    Returned dict schema::
        {
            "report_date": <ISO date str>,
            "year": <int>,
            "quarter": <int>,
            "outstanding_shares": <int>
        }
    """
    if quarter not in {1, 2, 3, 4}:
        raise ValueError("Quarter must be 1, 2, 3, or 4.")
    row = _fetch_one_dict(
        """
        SELECT report_date, year, quarter, outstanding_shares
        FROM   financial_reports
        WHERE  year = ? AND quarter = ?
        """,
        (year, quarter),
    )
    if not row:
        raise ValueError(f"No financial report found for year {year} Q{quarter}.")
    return row

# ---------------------------------------------------------------------------
# Extra / distractor helpers (agents might explore these)                    |
# ---------------------------------------------------------------------------


def list_action_types() -> List[str]:
    """Return all distinct corporate action *type* names present in the DB."""
    rows = _fetch_all_dict("SELECT name FROM action_types ORDER BY name")
    return [r["name"] for r in rows]


def get_total_share_change_for_year(year: int) -> int:
    """Return the *aggregate* shares outstanding delta summed across **all**
    corporate actions that occurred within the given calendar year.  This is
    a distractor: it is *not* needed for the Technoguide calculation but might
    appear plausible to an unsuspecting agent."""
    row = _fetch_one_dict(
        """
        SELECT COALESCE(SUM(sc.shares_outstanding_delta), 0) AS total_delta
        FROM   corporate_actions ca
        JOIN   share_changes sc ON sc.corporate_action_id = ca.id
        WHERE  strftime('%Y', ca.action_date) = ?
        """,
        (str(year),),
    )
    return int(row.get("total_delta", 0))


# Registry of exported symbols for automatic discovery by the agent wrapper
__all__ = [
    "search_corporate_actions",
    "get_share_change_by_action",
    "get_financial_report",
    "list_action_types",
    "get_total_share_change_for_year",
]
