import sqlite3
from typing import Optional, List, Tuple, Dict

"""
A richer toolset built on top of the augmented synthetic database (see
`synthetic_db_generator_augmented.py`).  Each tool is a thin, documented
abstraction that hides raw SQL from the language-model agent.

The tools are deliberately designed so that arriving at the final answer
requires several independent calls (e.g. resolving a metric name/alias to an
ID, then fetching the yearly values, then performing an arithmetic
calculation).  A handful of additional helper / distractor tools are exposed
as well so that an optimal plan is not immediately obvious.
"""

_DB_PATH = "synthetic_finance.db"  # default location; can be overwritten for testing

# ---------------------------------------------------------------------------
# Low-level helpers (NOT exposed to the agent)  --------------------------------
# ---------------------------------------------------------------------------

def _query_single(conn: sqlite3.Connection, query: str, params: tuple) -> Optional[Tuple]:
    cur = conn.cursor()
    cur.execute(query, params)
    return cur.fetchone()


def _query_all(conn: sqlite3.Connection, query: str, params: tuple = ()) -> List[Tuple]:
    cur = conn.cursor()
    cur.execute(query, params)
    return cur.fetchall()


# ---------------------------------------------------------------------------
# Exposed tools  -------------------------------------------------------------
# ---------------------------------------------------------------------------

def resolve_metric_name(name_or_alias: str) -> Optional[int]:
    """Resolve a metric *name* or *alias* to its internal numeric identifier.

    Parameters
    ----------
    name_or_alias : str
        A canonical metric name *or* any alias registered for that metric.

    Returns
    -------
    Optional[int]
        The unique ``metric_id`` used inside the database, or ``None`` if the
        string cannot be resolved.
    """
    conn = sqlite3.connect(_DB_PATH)

    # First try exact match against canonical names
    row = _query_single(
        conn,
        "SELECT id FROM financial_metrics WHERE LOWER(name) = LOWER(?)",
        (name_or_alias,),
    )
    if row:
        conn.close()
        return row[0]

    # Fallback: look through aliases
    row = _query_single(
        conn,
        "SELECT metric_id FROM metric_aliases WHERE LOWER(alias) = LOWER(?)",
        (name_or_alias,),
    )
    conn.close()
    if row:
        return row[0]
    return None


def get_metric_value(metric_id: int, year: int) -> Optional[int]:
    """Fetch the *amount* (in millions) for a given ``metric_id`` and year."""
    conn = sqlite3.connect(_DB_PATH)
    row = _query_single(
        conn,
        "SELECT amount_millions FROM yearly_financials WHERE metric_id = ? AND year = ?",
        (metric_id, year),
    )
    conn.close()
    return row[0] if row else None


def compute_change(new_value: int, old_value: int) -> int:
    """Return ``new_value - old_value``.  Raises ``ValueError`` if any is ``None``."""
    if new_value is None or old_value is None:
        raise ValueError("Both operands must be non-None to compute the change.")
    return new_value - old_value

# ---------------------------------------------------------------------------
# Additional / distractor helpers -------------------------------------------
# ---------------------------------------------------------------------------


def list_all_metric_aliases(metric_id: int) -> List[str]:
    """List every alias registered for a given metric (noise but sometimes handy)."""
    conn = sqlite3.connect(_DB_PATH)
    rows = _query_all(conn, "SELECT alias FROM metric_aliases WHERE metric_id = ?", (metric_id,))
    conn.close()
    return [r[0] for r in rows]


def list_business_units() -> List[str]:
    """Return the names of all business units in the database (purely distractor)."""
    conn = sqlite3.connect(_DB_PATH)
    rows = _query_all(conn, "SELECT unit_name FROM business_units", ())
    conn.close()
    return [r[0] for r in rows]


def get_unit_metric_value(unit_name: str, metric_id: int, year: int) -> Optional[int]:
    """Retrieve a metric value for a particular business unit and year (distractor)."""
    conn = sqlite3.connect(_DB_PATH)
    row = _query_single(
        conn,
        """
        SELECT uf.amount_millions
        FROM unit_financials AS uf
        JOIN business_units AS bu ON bu.id = uf.business_unit_id
        WHERE LOWER(bu.unit_name) = LOWER(?) AND uf.metric_id = ? AND uf.year = ?
        """,
        (unit_name, metric_id, year),
    )
    conn.close()
    return row[0] if row else None

# ---------------------------------------------------------------------------
# Convenience constant: the canonical metric name required to answer the task
# ---------------------------------------------------------------------------
TASK_RELEVANT_METRIC_NAME = "carrying amount reported on the consolidated balance sheet"
