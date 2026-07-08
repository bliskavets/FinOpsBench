import sqlite3
from typing import Tuple, List, Dict, Any

_DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _run_query(query: str, params: Tuple[Any, ...] = ()) -> List[Tuple]:
    """Lightweight helper to run read-only queries against the finance DB."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def get_net_income_change(year_a: int, year_b: int) -> float:
    """Return the change (in millions of USD) in net income from *year_a* to *year_b*.

    Positive number means an increase, negative means a decrease.
    Example: get_net_income_change(2015, 2016) -> 3.9
    """
    rows = _run_query(
        """
        SELECT change_million
        FROM net_income_changes
        WHERE year_a = ? AND year_b = ?
        """,
        (year_a, year_b),
    )
    if not rows:
        raise ValueError(f"No net-income change stored for {year_a} → {year_b}.")
    # there should be a single row
    return float(rows[0][0])


def list_available_year_pairs() -> List[Tuple[int, int]]:
    """Return all (year_a, year_b) pairs that have a recorded net-income change.

    This can be used by an agent to discover what comparisons are present before
    requesting a specific change.
    """
    rows = _run_query(
        "SELECT year_a, year_b FROM net_income_changes ORDER BY year_a, year_b"
    )
    return [(int(r[0]), int(r[1])) for r in rows]


def describe_net_income_change(year_a: int, year_b: int) -> str:
    """Return a human-readable sentence describing the net-income change.

    Example output: "Net income increased by $3.9 million from 2015 to 2016."
    This is a convenience wrapper around `get_net_income_change` that can serve
    as an alternative pathway for the agent (possibly creating distractions).
    """
    change = get_net_income_change(year_a, year_b)
    direction = "increased" if change >= 0 else "decreased"
    return f"Net income {direction} by ${abs(change):.1f} million from {year_a} to {year_b}."