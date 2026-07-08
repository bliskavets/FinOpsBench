import os
import sqlite3
from typing import List, Optional

"""
Augmented tool-set for interrogating the synthetic finance database produced by
`synthetic_db_generator_augmented.py`.  The schema is more elaborate than in
step-1, therefore the helper functions below expose *layered* abstractions.  An
agent must typically combine several of them (multi-hop reasoning) in order to
obtain a final figure of interest.

IMPORTANT:  These are the ONLY sanctioned accessors for the database.  Direct
SQL access is disallowed for agents.
"""

# The path to the SQLite DB can be overridden via the environment if desired.
DEFAULT_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Low-level internal helpers (NOT exposed to the agent).
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a read-only SQLite connection to the synthetic DB."""
    # The `uri=True` trick enables opening the DB in read-only mode using the
    # file URI scheme (`mode=ro`).  That provides some extra safety.
    db_uri = f"file:{DEFAULT_DB_PATH}?mode=ro"
    return sqlite3.connect(db_uri, uri=True)


def _fetch_one(sql: str, params: tuple):
    with _get_connection() as conn:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
    return row


# ---------------------------------------------------------------------------
# Public tools – these functions are visible to the LLM agent.
# ---------------------------------------------------------------------------

def list_all_metric_names() -> List[str]:
    """Return every *canonical* metric name available in the warehouse."""
    sql = "SELECT name FROM metrics ORDER BY name;"
    with _get_connection() as conn:
        cur = conn.execute(sql)
        return [r[0] for r in cur.fetchall()]


def list_aliases_for_metric(metric_name: str) -> List[str]:
    """Return all known aliases for a given *canonical* metric name."""
    sql = (
        "SELECT alias FROM metric_aliases "
        "JOIN metrics USING(metric_id) "
        "WHERE lower(name) = lower(?) ORDER BY alias;"
    )
    with _get_connection() as conn:
        cur = conn.execute(sql, (metric_name,))
        return [r[0] for r in cur.fetchall()]


def resolve_to_metric_id(name_or_alias: str) -> Optional[int]:
    """Translate a canonical metric *name* OR any *alias* to its numeric id.

    Returns None if the token cannot be resolved.
    """
    # 1) Exact match on canonical name
    row = _fetch_one(
        "SELECT metric_id FROM metrics WHERE lower(name) = lower(?)", (name_or_alias,)
    )
    if row:
        return int(row[0])

    # 2) Match against aliases
    row = _fetch_one(
        "SELECT metric_id FROM metric_aliases WHERE lower(alias) = lower(?)",
        (name_or_alias,),
    )
    return None if row is None else int(row[0])


def get_value_by_metric_id(year: int, metric_id: int) -> float:
    """Return the value for a given *metric id* and *year*.

    Raises KeyError if either the year or the metric value is missing.
    """
    year_row = _fetch_one("SELECT year_id FROM years WHERE year = ?", (year,))
    if year_row is None:
        raise KeyError(f"Year {year} not present in the database.")
    year_id = year_row[0]

    row = _fetch_one(
        "SELECT value FROM financial_values WHERE year_id = ? AND metric_id = ?",
        (year_id, metric_id),
    )
    if row is None:
        raise KeyError("Value for metric_id=%s, year=%s not found" % (metric_id, year))
    return float(row[0])


def get_metric_value(year: int, metric_name_or_alias: str) -> float:
    """Retrieve a metric's numeric value via *name or alias* in one step.

    This is a convenience wrapper around `resolve_to_metric_id` +
    `get_value_by_metric_id`.  Agents who wish to practise fine-grained
    reasoning may still call the lower-level helpers directly.
    """
    mid = resolve_to_metric_id(metric_name_or_alias)
    if mid is None:
        raise KeyError(f"Unknown metric: {metric_name_or_alias}")
    return get_value_by_metric_id(year, mid)


# ---------------------------------------------------------------------------
# Small arithmetic helpers – these do not access the DB but can be handy.
# ---------------------------------------------------------------------------

def compute_ratio(numerator: float, denominator: float, precision: int = 3) -> str:
    """Return *numerator/denominator* rounded to the desired decimal precision.

    The result is returned as a string so that frameworks comparing answers as
    text have an easier time.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero; cannot compute ratio.")
    ratio = round(numerator / denominator, precision)
    # Strip trailing zeros (e.g. 1.500 -> 1.5) for cleaner output
    return ("%f" % ratio).rstrip("0").rstrip(".")
