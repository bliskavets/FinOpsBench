import sqlite3
from typing import List, Tuple

"""
Augmented tool-set that provides *indirect* access to the underlying
`synthetic_finance.db` produced by `synthetic_db_generator_augmented.py`.
None of the helpers expose raw SQL – each tool encapsulates a single,
well-defined information need so that an agent must compose several of
them to reach the final answer.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _connect():
    """Return a *new* SQLite connection to the synthetic DB."""
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def resolve_metric_alias(alias: str) -> int:
    """
    Resolve a human-readable *alias* to the canonical `metric_id` stored in
    the `metric_meta` table.

    Parameters
    ----------
    alias : str
        Any alias found in the `metric_aliases.alias` column, e.g.
        "dividend_yield", "dy", "volatility", …

    Returns
    -------
    int
        The integer primary-key that identifies the metric in
        `metric_meta.id`.
    """
    with _connect() as conn:
        cur = conn.execute("SELECT metric_id FROM metric_aliases WHERE alias = ?;", (alias,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Alias '{alias}' not found in database.")
        return int(row[0])


def list_metric_value_ids(metric_id: int, start_year: int, end_year: int, *, time_frame: str = "annual") -> List[int]:
    """
    Return the *row IDs* for a given `metric_id` that match all of:
        • A calendar year in the *inclusive* range [`start_year`, `end_year`]
        • A specific `time_frame` (defaults to "annual")

    The tool purposefully returns IDs instead of values to require callers
    to use an additional tool (`get_value_and_unit_by_id`) to retrieve the
    numeric content.
    """
    with _connect() as conn:
        cur = conn.execute(
            """
            SELECT id
            FROM   yearly_metric_values
            WHERE  metric_id = ?
              AND  year BETWEEN ? AND ?
              AND  time_frame = ?;
            """,
            (metric_id, start_year, end_year, time_frame),
        )
        return [int(r[0]) for r in cur.fetchall()]


def get_value_and_unit_by_id(value_id: int) -> Tuple[float, str]:
    """
    Fetch the numeric `value` *and* its text `unit` for a single row in
    `yearly_metric_values`, addressed via the primary key.

    Returns
    -------
    Tuple[float, str]
        A 2-tuple `(value, unit)` – for instance `(3.884, "%")`.
    """
    with _connect() as conn:
        cur = conn.execute(
            "SELECT value, unit FROM yearly_metric_values WHERE id = ?;", (value_id,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No yearly_metric_values row found with id={value_id}")
        return float(row[0]), row[1]

# ---------------------------------------------------------------------------
# Extra / distractor tools (not necessary for the optimal plan, but available)
# ---------------------------------------------------------------------------

def list_all_aliases_for_metric(metric_id: int) -> List[str]:
    """Return *every* alias string that refers to `metric_id`. Mostly a distractor."""
    with _connect() as conn:
        cur = conn.execute("SELECT alias FROM metric_aliases WHERE metric_id = ?;", (metric_id,))
        return [r[0] for r in cur.fetchall()]


def list_metric_value_ids_any_timeframe(metric_id: int, start_year: int, end_year: int) -> List[int]:
    """
    Same as `list_metric_value_ids`, but includes *all* time frames (annual +
    quarterly).  Useful yet noisier – an agent must still filter the results.
    """
    with _connect() as conn:
        cur = conn.execute(
            """
            SELECT id
            FROM   yearly_metric_values
            WHERE  metric_id = ?
              AND  year BETWEEN ? AND ?;
            """,
            (metric_id, start_year, end_year),
        )
        return [int(r[0]) for r in cur.fetchall()]


def get_metric_description(metric_id: int) -> str:
    """
    Provide the long-form textual description of a metric.  Purely informative –
    has no bearing on the numerical answer but might tempt the agent.
    """
    with _connect() as conn:
        cur = conn.execute("SELECT description FROM metric_meta WHERE id = ?;", (metric_id,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Metric id={metric_id} not found.")
        return row[0]