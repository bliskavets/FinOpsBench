import sqlite3
from functools import lru_cache
from typing import Tuple, List, Dict, Union

"""
Augmented toolset that exposes **only small, read-only helper functions** on top
of the synthetic_finance.db SQLite database.  The DB schema (see
`synthetic_db_generator_augmented.py`) is intentionally normalized; therefore an
agent must chain multiple tools to obtain any high-level insight.

Key design choices
------------------
1. **Catalog look-ups first**: segment & metric names are converted into integer
   primary keys via dedicated helper tools.  No numeric id means one must call
   those helpers first.
2. **Units awareness**: the raw financial number is stored together with a unit
   (e.g. "thousands_usd").  A separate conversion helper is required to obtain
   a figure expressed in *millions* of USD.
3. **Generic percentage utility**: a re-usable arithmetic helper that has no
   domain knowledge.

Besides the essential tools, we also expose a handful of *distractor* helpers –
for instance, functions that list all segments or metrics.  They are perfectly
valid but are **not necessary** for the shortest path toward the target answer.
This design choice encourages the evaluation LLM to reason about which tools it
really needs.
"""

DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers (not counted as public tools – they are *not* intended to be
# called by the agent directly but are re-used internally).
###############################################################################


@lru_cache(maxsize=None)
def _get_connection() -> sqlite3.Connection:
    """Return a *cached* read-only SQLite connection to the finance DB."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


def _fetch_one(query: str, params: tuple) -> Union[tuple, None]:
    conn = _get_connection()
    cur = conn.execute(query, params)
    return cur.fetchone()


###############################################################################
# Public tools
###############################################################################


def get_segment_id_by_name(segment_name: str) -> int:
    """Resolve a *segment* name to its integer primary key.

    Example: "Institutional Client Services" ➜ 3
    Raises ValueError if the name does not exist.
    """
    row = _fetch_one(
        "SELECT id FROM segments WHERE name = ?;",
        (segment_name,),
    )
    if row is None:
        raise ValueError(f"Unknown segment name: {segment_name}")
    return row[0]


def get_metric_id_by_name(metric_name: str) -> int:
    """Resolve a *metric* name to its integer primary key.

    Example: "Pre-Tax Earnings" ➜ 2
    Raises ValueError if the name does not exist.
    """
    row = _fetch_one(
        "SELECT id FROM metrics WHERE name = ?;",
        (metric_name,),
    )
    if row is None:
        raise ValueError(f"Unknown metric name: {metric_name}")
    return row[0]


def get_raw_financial_result(segment_id: int, metric_id: int, year: int) -> Tuple[float, str]:
    """Return the *raw* value & its unit for a given (segment, metric, year).

    The value is exactly as stored in the DB (no unit conversion).  The second
    element of the tuple is the *unit* key (e.g. "thousands_usd").
    Raises ValueError if no row is found.
    """
    row = _fetch_one(
        """
        SELECT value, unit
          FROM financial_results
         WHERE segment_id = ? AND metric_id = ? AND year = ?;
        """,
        (segment_id, metric_id, year),
    )
    if row is None:
        raise ValueError(
            f"No financial result for segment_id={segment_id}, metric_id={metric_id}, year={year}."
        )
    return row[0], row[1]


def convert_value_to_millions_usd(raw_value: float, unit_name: str) -> float:
    """Convert *raw_value* expressed in *unit_name* into millions of USD.

    The function looks up the multiplier in the `units` catalogue and applies
    it.  E.g. (4_317_000, "thousands_usd") ➜ 4317.0
    """
    row = _fetch_one(
        "SELECT multiplier_to_millions FROM units WHERE name = ?;",
        (unit_name,),
    )
    if row is None:
        raise ValueError(f"Unknown unit: {unit_name}")
    multiplier = row[0]
    return raw_value * multiplier


def calculate_percentage_change(current_value: float, previous_value: float) -> float:
    """Generic percentage-change helper.

    Positive result means growth; negative means decline.  The number is **not**
    rounded – that is left to the calling code.
    """
    if previous_value == 0:
        raise ZeroDivisionError("Cannot calculate percentage change from a zero baseline.")
    return (current_value - previous_value) / previous_value * 100.0


# ---------------------------------------------------------------------------
# Optional / distractor helpers
# ---------------------------------------------------------------------------

def list_all_segments() -> List[str]:
    """Return all segment names (useful but not critical)."""
    conn = _get_connection()
    cur = conn.execute("SELECT name FROM segments ORDER BY name;")
    return [row[0] for row in cur.fetchall()]


def list_all_metrics() -> List[str]:
    """Return all metric names (useful but not critical)."""
    conn = _get_connection()
    cur = conn.execute("SELECT name FROM metrics ORDER BY name;")
    return [row[0] for row in cur.fetchall()]


def get_unit_multiplier(unit_name: str) -> float:
    """Expose the multiplier for a given unit (mostly redundant)."""
    row = _fetch_one(
        "SELECT multiplier_to_millions FROM units WHERE name = ?;",
        (unit_name,),
    )
    if row is None:
        raise ValueError(f"Unknown unit: {unit_name}")
    return row[0]
