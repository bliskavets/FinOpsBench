import sqlite3
from functools import lru_cache
from typing import List, Tuple, Optional

"""
A richer set of abstractions for the augmented synthetic finance database created
by `synthetic_db_generator_augmented.py`.

The goal is *not* to expose raw SQL to a future reasoning agent.  Instead, we
wrap common look-ups and numeric utilities in individual Python callables that
can be invoked as "tools" via a ToolCallingAgent.

Design notes:
1.  We deliberately split the retrieval of a metric value into several atomic
    tools (metric-id lookup ➜ raw value ➜ unit code ➜ conversion).  This forces
    an agent to perform at least a three-hop chain to obtain a number in the
    desired unit before it can compute the final percentage change.
2.  Conversion is generic – the same helper can translate any amount between
    the unit codes declared in the `units` table (`USD`, `USD_MILLIONS`, etc.).
3.  A calculation helper is provided to compute percentage change once both
    year-specific values have been normalised to the same unit.
"""

DB_PATH = "synthetic_finance.db"  # default path used by the DB generators


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def _get_connection(path: Optional[str] = None):
    """Return a cached SQLite connection (read-only)."""
    return sqlite3.connect(path or DB_PATH)


# ---------------------------------------------------------------------------
# Tool definitions (to be exposed to the agent)
# ---------------------------------------------------------------------------

def list_metric_codes() -> List[str]:
    """Return a list of all *metric_code* strings known to the system."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT metric_code FROM metrics_catalog ORDER BY metric_code;")
    return [row[0] for row in cur.fetchall()]


def get_metric_id(metric_code: str) -> int:
    """Translate a *metric_code* (e.g. 'average_dear') into its numeric id.

    Raises a ValueError if the metric is unknown.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT metric_id FROM metrics_catalog WHERE metric_code = ?;
        """,
        (metric_code,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown metric_code: {metric_code}")
    return row[0]


def get_raw_metric_value(metric_id: int, fiscal_year: int) -> float:
    """Retrieve the *raw* numeric amount stored for the given metric/year.

    The value is returned exactly as stored in the DB – *no unit conversion*
    is applied here.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value_raw FROM dear_values
        WHERE metric_id = ? AND fiscal_year = ?;
        """,
        (metric_id, fiscal_year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No record found for metric_id={metric_id}, fiscal_year={fiscal_year}"
        )
    return row[0]


def get_unit_code_for_metric_value(metric_id: int, fiscal_year: int) -> str:
    """Return the *unit_code* (e.g. 'USD') associated with a metric's value."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT u.unit_code
        FROM dear_values dv
        JOIN units u ON dv.unit_id = u.unit_id
        WHERE dv.metric_id = ? AND dv.fiscal_year = ?;
        """,
        (metric_id, fiscal_year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"Unit not found for metric_id={metric_id}, fiscal_year={fiscal_year}"
        )
    return row[0]


def get_unit_multiplier(unit_code: str) -> float:
    """Return the numeric multiplier that converts *unit_code* into plain USD.

    Example:   'USD'           -> 1.0
               'USD_MILLIONS'  -> 1e-6
               'USD_THOUSANDS' -> 1e-3
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT multiplier FROM units WHERE unit_code = ?;", (unit_code,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown unit_code: {unit_code}")
    return row[0]


def convert_unit(value: float, from_unit_code: str, to_unit_code: str) -> float:
    """Convert *value* from *from_unit_code* to *to_unit_code*.

    The conversion is performed via the canonical base of *raw USD*.
    """
    from_mult = get_unit_multiplier(from_unit_code)
    to_mult = get_unit_multiplier(to_unit_code)

    # First, transform to plain USD, then to target unit.
    value_in_usd = value * from_mult  # because stored value_raw * multiplier == USD
    converted = value_in_usd / get_unit_multiplier(to_unit_code)
    return converted


def calculate_percent_change(old_value: float, new_value: float, precision: int = 1) -> float:
    """Compute percentage change from *old_value* to *new_value*.

    The result is rounded to *precision* decimal places.
    """
    if old_value == 0:
        raise ValueError("old_value must be non-zero to compute percent change")
    pct = ((new_value - old_value) / old_value) * 100
    return round(pct, precision)


# Convenience helper – optional but handy for quick manual checks

def get_metric_value_in_millions(metric_code: str, fiscal_year: int) -> float:
    """Return the requested metric/year value in *USD millions* in one hop.

    This helper stitches together several atomic calls above but is *not*
    strictly required in the multi-hop agent trajectory.  Including it offers a
    potential shortcut for more capable agents yet the existence of more
    granular tools keeps the environment multi-path.
    """
    m_id = get_metric_id(metric_code)
    raw_val = get_raw_metric_value(m_id, fiscal_year)
    unit_code = get_unit_code_for_metric_value(m_id, fiscal_year)
    return convert_unit(raw_val, unit_code, "USD_MILLIONS")
