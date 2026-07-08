import sqlite3
from typing import Dict, List, Tuple, Optional

"""
A higher-level, human-oriented toolkit that exposes *abstract* accessors on top
of the augmented synthetic database produced by
`synthetic_db_generator_augmented.py`.

The design goal is that a reasoning agent must string several tool calls
together (multi-hop) in order to solve the original task while being tempted by
plausible distractors.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent via docstrings)
# ---------------------------------------------------------------------------

def _run_query(query: str, params: Tuple = ()) -> List[Tuple]:
    con = sqlite3.connect(DB_PATH)
    try:
        cur = con.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
        return rows
    finally:
        con.close()


def _fetch_one(query: str, params: Tuple = ()) -> Optional[Tuple]:
    rows = _run_query(query, params)
    return rows[0] if rows else None


# ---------------------------------------------------------------------------
# Unit-conversion utilities
# ---------------------------------------------------------------------------

def convert_unit(amount: float, from_unit: str, to_unit: str) -> float:
    """Convert *amount* from *from_unit* to *to_unit* using the conversion table
    in the DB.  Supported units: "million", "billion" (and any future ones that
    appear in the table).
    """
    if from_unit == to_unit:
        return amount
    row = _fetch_one(
        "SELECT factor FROM unit_conversions WHERE from_unit = ? AND to_unit = ?;",
        (from_unit.lower(), to_unit.lower()),
    )
    if row is None:
        raise ValueError(f"No conversion factor stored for {from_unit}->{to_unit}")
    factor = row[0]
    return amount * factor


# ---------------------------------------------------------------------------
# Metric catalogue helpers
# ---------------------------------------------------------------------------

def get_metric_id(metric_name: str) -> Optional[int]:
    """Return the numeric *metric_id* for the given *metric_name* (case-insensitive)
    or *None* if the metric is not found."""
    row = _fetch_one(
        "SELECT metric_id FROM metrics WHERE LOWER(name) = LOWER(?);",
        (metric_name,),
    )
    return row[0] if row else None


def get_metric_preferred_unit(metric_id: int) -> str:
    """Return the preferred (canonical) unit string for the given metric_id."""
    row = _fetch_one(
        "SELECT preferred_unit FROM metrics WHERE metric_id = ?;", (metric_id,)
    )
    if row is None:
        raise ValueError(f"metric_id {metric_id} not found in catalogue")
    return row[0]


# ---------------------------------------------------------------------------
# Performance-target related tools
# ---------------------------------------------------------------------------

def get_performance_target_value(year: int, metric_name: str) -> Tuple[float, str]:
    """Return the *target* value for *metric_name* in *year* and the unit string.

    Example:  get_performance_target_value(2011, "Operating Cash Flow") →
              (3.35, "billion")
    """
    m_id = get_metric_id(metric_name)
    if m_id is None:
        raise ValueError(f"Metric '{metric_name}' not found")
    row = _fetch_one(
        """
        SELECT target_value, unit
          FROM performance_targets
         WHERE year = ? AND metric_id = ?;
        """,
        (year, m_id),
    )
    if row is None:
        raise ValueError(
            f"No performance target stored for {metric_name} in {year}")
    return row[0], row[1]


# ---------------------------------------------------------------------------
# Actual (realised) results – operating cash flow per segment
# ---------------------------------------------------------------------------

def list_business_segments() -> List[str]:
    """Return a list of all business-segment names recorded in the DB."""
    rows = _run_query("SELECT segment_name FROM segments ORDER BY segment_id;")
    return [r[0] for r in rows]


def get_segment_cash_flow(year: int, segment_name: str, output_unit: str) -> float:
    """Fetch the operating-cash-flow amount for the specified *segment* and *year*,
    converted to *output_unit* ("million"/"billion").  Raises ValueError if not
    found.
    """
    row = _fetch_one(
        """
        SELECT o.cash_flow, o.unit
          FROM operating_cash_flow_segment AS o
          JOIN segments                 AS s ON s.segment_id = o.segment_id
         WHERE o.year = ? AND LOWER(s.segment_name) = LOWER(?);
        """,
        (year, segment_name),
    )
    if row is None:
        raise ValueError(
            f"Cash-flow record not found for segment '{segment_name}' in {year}")
    amount_raw, stored_unit = row
    return convert_unit(amount_raw, stored_unit, output_unit)


def aggregate_operating_cash_flow(year: int, output_unit: str = "billion") -> float:
    """Return the *total* operating cash flow for *year* summed across all
    segments, expressed in *output_unit*.
    """
    segments = list_business_segments()
    total = 0.0
    for seg in segments:
        try:
            total += get_segment_cash_flow(year, seg, output_unit)
        except ValueError:
            # Segment may lack data for certain years – just skip.
            continue
    return total


# ---------------------------------------------------------------------------
# Generic percentage helper
# ---------------------------------------------------------------------------

def compute_percentage(part: float, whole: float) -> float:
    """Compute *part / whole × 100* and return a float."""
    if whole == 0:
        raise ValueError("Cannot divide by zero for percentage calculation")
    return (part / whole) * 100


# ---------------------------------------------------------------------------
# Distractor helper – irrelevant to the main task but available to the agent
# ---------------------------------------------------------------------------

def get_eps_target(year: int) -> float:
    """Return the *Earnings-Per-Share* target value for *year* (in dollars).  This
    function exists purely as a plausible-looking distractor for agents that do
    not properly track the task.  Raises if the target is missing."""
    eps_value, _unit = get_performance_target_value(year, "Earnings Per Share")
    return eps_value
