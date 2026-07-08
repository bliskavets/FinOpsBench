import sqlite3
from pathlib import Path
from typing import List, Any, Tuple

"""
Augmented toolset that exposes *high-level*, task-oriented helpers rather than
raw SQL.  Every tool is a simple (non-async) Python function – this is the
interface expected by `smol-agents` when it wraps them as callable tools for
a language-model agent.

Schema recap (created by `synthetic_db_generator_augmented.py`)
--------------------------------------------------------------
metrics(id, canonical_name)
metric_aliases(alias, metric_id)
metric_values(metric_id, year, amount)
metric_changes(metric_id, year_from, year_to, dollar_change, half_percent_change)
metric_groups(id, name)
group_membership(group_id, metric_id)

Design notes
------------
1.  The *primary* path to the correct answer is a three-hop trajectory:
    (a)  resolve an alias -> canonical metric name;
    (b)  fetch the dollar change for the canonical metric between two years;
    (c)  fetch the half-percentage figure between the same two years and
         combine the two pieces of information in the agent code.

2.  We purposefully expose several broader / exploratory helpers to make the
    environment richer and to tempt large-language-model agents into longer or
    sub-optimal reasoning chains:
      – The group-based listing utilities return many distractor metrics.
      – Generic *yearly amount* helpers allow an alternate, but longer, route
        that requires the agent to compute the percentage directly from the
        raw numbers.

3.  No tool gives a *direct* answer.  Every route demands at least one
    arithmetic step to obtain the final percentage value (-33 %).
"""

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers – NOT exposed as tools
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple[Any, ...]) -> Any:
    """Run a parametrised SELECT expected to yield exactly one row/column."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = lambda cur, row: row[0]
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Query returned no rows: {query!r} {params!r}")
        return row


def _fetch_all(query: str, params: Tuple[Any, ...]) -> List[Any]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return [r[0] for r in cur.fetchall()]


def _metric_id_from_any(name_or_alias: str) -> int:
    """Return the *id* of a metric given its canonical name **or** an alias."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        # first: try canonical
        row = cur.execute(
            "SELECT id FROM metrics WHERE canonical_name = ?", (name_or_alias,)
        ).fetchone()
        if row:
            return row[0]
        # second: alias lookup
        row = cur.execute(
            "SELECT metric_id FROM metric_aliases WHERE alias = ?", (name_or_alias,)
        ).fetchone()
        if row:
            return row[0]
        raise ValueError(f"Unknown metric or alias: {name_or_alias!r}")


# ---------------------------------------------------------------------------
# Public tool functions – these are the only objects that the agent will see
# ---------------------------------------------------------------------------

def resolve_alias_to_canonical(alias: str) -> str:
    """Translate *alias* into the *canonical* metric name used in the database.

    Example
    -------
    >>> resolve_alias_to_canonical("cg_distributions")
    'capital_gain_distributions_received'
    """
    with sqlite3.connect(DB_PATH) as conn:
        # direct hit in aliases?
        row = conn.execute(
            """
            SELECT m.canonical_name
            FROM metric_aliases AS a
            JOIN metrics        AS m ON m.id = a.metric_id
            WHERE a.alias = ?
            """,
            (alias,),
        ).fetchone()
        if row:
            return row[0]
        # maybe the caller already supplied the canonical name – verify it
        row = conn.execute(
            "SELECT canonical_name FROM metrics WHERE canonical_name = ?",
            (alias,),
        ).fetchone()
        if row:
            return row[0]
    raise ValueError(f"Alias {alias!r} cannot be resolved to any metric.")


def get_metric_dollar_change(metric_name: str, year_from: int, year_to: int) -> float:
    """Return the *signed* dollar change for *metric_name* between two years.

    Positive → increase, Negative → decrease.  The function accepts a canonical
    name **or** an alias; internally everything is mapped to the canonical id.
    """
    m_id = _metric_id_from_any(metric_name)
    query = (
        "SELECT dollar_change FROM metric_changes "
        "WHERE metric_id = ? AND year_from = ? AND year_to = ?"
    )
    return float(_fetch_one(query, (m_id, year_from, year_to)))


def get_metric_half_percent_change(metric_name: str, year_from: int, year_to: int) -> float:
    """Return the *half* of the absolute percentage change shown in parentheses.

    Always a non-negative number.  The caller must determine the algebraic sign
    separately (for instance by inspecting `get_metric_dollar_change`).
    """
    m_id = _metric_id_from_any(metric_name)
    query = (
        "SELECT half_percent_change FROM metric_changes "
        "WHERE metric_id = ? AND year_from = ? AND year_to = ?"
    )
    return float(_fetch_one(query, (m_id, year_from, year_to)))


def get_metric_yearly_amount(metric_name: str, year: int) -> float:
    """Fetch the absolute *amount* (in millions) reported for *year*."""
    m_id = _metric_id_from_any(metric_name)
    query = "SELECT amount FROM metric_values WHERE metric_id = ? AND year = ?"
    return float(_fetch_one(query, (m_id, year)))


def list_metrics_in_group(group_name: str) -> List[str]:
    """Return the canonical names of all metrics belonging to *group_name*.

    This utility can be used by an agent to discover potentially relevant
    metrics.  Many irrelevant ones are deliberately present to introduce
    distraction.
    """
    query = (
        """
        SELECT m.canonical_name
        FROM metric_groups      AS g
        JOIN group_membership   AS gm ON gm.group_id = g.id
        JOIN metrics            AS m  ON m.id  = gm.metric_id
        WHERE g.name = ?
        ORDER BY m.canonical_name
        """
    )
    return _fetch_all(query, (group_name,))

# ---------------------------------------------------------------------------
# A couple of *secondary* helpers to inject benign distractions
# ---------------------------------------------------------------------------

def list_all_groups() -> List[str]:
    """Return every group name in the database (mostly for exploration)."""
    return _fetch_all("SELECT name FROM metric_groups ORDER BY name", ())


def get_random_metric_from_group(group_name: str) -> str:
    """Return a random metric canonical name from *group_name* (for fun)."""
    import random

    metrics = list_metrics_in_group(group_name)
    if not metrics:
        raise ValueError(f"Group {group_name!r} is empty or unknown.")
    return random.choice(metrics)
