"""tools_augmented.py
--------------------------------
A richer collection of callable tools that sit on top of the *augmented* synthetic
SQLite database created in `synthetic_db_generator_augmented.py`.

Only the functions included in the `__all__` list are exposed to an agent.  All
low-level helpers remain private to avoid giving the agent raw SQL powers.
"""

import sqlite3
from typing import List, Tuple, Optional

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers – NOT exposed to the agent
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple = ()) -> Optional[int]:
    """Return a single integer (or None) resulting from a SQL query."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Return a list of rows resulting from a SQL query."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Exposed tools (ordered roughly from "very relevant" to "likely a distraction")
# ---------------------------------------------------------------------------

def get_beginning_nonvested_units(fiscal_year: int) -> int:
    """
    Return the number of *non-vested* performance share units that were
    outstanding at the BEGINNING of the specified fiscal year.
    """
    query = (
        "SELECT units FROM share_unit_balances "
        "WHERE fiscal_year = ? AND snapshot = 'BEGINNING' "
        "  AND vesting_status = 'non-vested'"
    )
    value = _fetch_one(query, (fiscal_year,))
    if value is None:
        raise ValueError(f"No beginning balance found for FY-{fiscal_year}.")
    return value


def get_net_units_for_event_type(fiscal_year: int, event_type: str) -> int:
    """
    Return the *net* number of units (sum of signed values) linked to a specific
    `event_type` (e.g. "GRANT", "VESTING", "CANCELLATION") that occurred during
    the given fiscal year.
    """
    query = (
        "SELECT COALESCE(SUM(units), 0) FROM share_unit_events "
        "WHERE fiscal_year = ? AND UPPER(event_type) = UPPER(?)"
    )
    return _fetch_one(query, (fiscal_year, event_type)) or 0


def compute_year_end_without_grants(start_units: int, vesting_change: int) -> int:
    """
    Hypothetical helper: given the beginning outstanding *non-vested* units and
    the net change due to vesting/transfer, compute what the **year-end**
    non-vested balance *would have been* *if no new grants occurred* in that
    fiscal year.
    """
    return start_units + vesting_change

# ---------------------------------------------------------------------------
# Supplementary / potentially distracting tools
# ---------------------------------------------------------------------------

def get_total_granted_units(fiscal_year: int) -> int:
    """Return the total number of units granted during the specified year."""
    return get_net_units_for_event_type(fiscal_year, "GRANT")


def list_all_event_types_for_year(fiscal_year: int) -> List[Tuple[str, int]]:
    """
    Provide a list of (event_type, net_units) pairs for every distinct event
    that took place during the requested fiscal year.  This may include GRANT,
    VESTING, CANCELLATION, etc.
    """
    query = (
        "SELECT event_type, SUM(units) AS net_units "
        "FROM share_unit_events "
        "WHERE fiscal_year = ? "
        "GROUP BY event_type"
    )
    return _fetch_all(query, (fiscal_year,))


__all__ = [
    # Core tools needed for the correct multi-hop plan
    "get_beginning_nonvested_units",
    "get_net_units_for_event_type",
    "compute_year_end_without_grants",
    # Additional tools (noise / exploration)
    "get_total_granted_units",
    "list_all_event_types_for_year",
]