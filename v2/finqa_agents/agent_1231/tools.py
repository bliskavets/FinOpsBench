import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"  # central database file used in this environment

# ---------------------------------------------------------------------------
# Low-level helpers (kept private – not part of the public toolset)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple) -> Union[int, float, str, None]:
    """Internal helper to run a single-row, single-column SELECT against the DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]

# ---------------------------------------------------------------------------
# Public tool functions available to the agent
# ---------------------------------------------------------------------------

def list_available_equity_award_types() -> List[str]:
    """Return a list of distinct equity award types existing in the database."""
    query = "SELECT DISTINCT award_type FROM equity_awards"
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query)
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_units_granted_for_award(award_type: str) -> int:
    """Return the number of units granted for the specified equity award type.

    Example:
        >>> get_units_granted_for_award("RSU")
        1416543
    """
    query = "SELECT units_granted FROM equity_awards WHERE award_type = ?"
    result = _fetch_one(query, (award_type,))
    if result is None:
        raise ValueError(f"No data found for award_type = {award_type}")
    return int(result)


def get_fair_value_per_unit_for_award(award_type: str) -> float:
    """Return the weighted-average grant-date fair value per unit for the given award type.

    Example:
        >>> get_fair_value_per_unit_for_award("RSU")
        17.03
    """
    query = "SELECT fair_value_per_unit FROM equity_awards WHERE award_type = ?"
    result = _fetch_one(query, (award_type,))
    if result is None:
        raise ValueError(f"No data found for award_type = {award_type}")
    return float(result)

# Optional helper that could distract an uninformed agent (not strictly needed)

def compute_total_deemed_proceeds(award_type: str) -> float:
    """Return units_granted * fair_value_per_unit for the given award type.

    Although an agent could derive the answer by multiplying two earlier
    tools, this direct helper exists in case the agent chooses a shortcut.
    """
    units = get_units_granted_for_award(award_type)
    price = get_fair_value_per_unit_for_award(award_type)
    return units * price
