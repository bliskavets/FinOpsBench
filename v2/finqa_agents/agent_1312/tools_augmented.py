import sqlite3
from typing import List, Optional, Union

# NOTE: the augmented database generator saves/overwrites the DB in this path.
DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _get_single_val(sql: str, params: tuple = ()) -> Optional[Union[int, float, str]]:
    """Run *sql* expecting at most one row/one column; return the scalar value."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def _get_rows(sql: str, params: tuple = ()) -> List[tuple]:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# TOOLS EXPOSED TO AN AGENT
# ---------------------------------------------------------------------------

# 1) Discovery utilities -----------------------------------------------------

def list_segment_codes() -> List[str]:
    """Return all business-segment short codes present in the database (e.g., ["MST", "AERO", ...])."""
    rows = _get_rows("SELECT segment_code FROM segments ORDER BY segment_code ASC;")
    return [r[0] for r in rows]


def get_segment_full_name(segment_code: str) -> Optional[str]:
    """Given a segment short code (e.g., "MST"), return the human-readable name (e.g., "Mission Systems & Training")."""
    return _get_single_val("SELECT segment_name FROM segments WHERE segment_code = ?;", (segment_code,))


def list_metric_codes_for_segment(segment_code: str) -> List[str]:
    """Return a list of metric-codes that have at least one entry for *segment_code*."""
    sql = """
        SELECT DISTINCT m.metric_code
        FROM metrics AS m
        JOIN financials AS f ON f.metric_id = m.id
        JOIN segments  AS s ON f.segment_id = s.id
        WHERE s.segment_code = ?
        ORDER BY m.metric_code;
    """
    rows = _get_rows(sql, (segment_code,))
    return [r[0] for r in rows]


def get_metric_description(metric_code: str) -> Optional[str]:
    """Return the long description for a metric code such as "OPER_PROF"."""
    return _get_single_val("SELECT description FROM metrics WHERE metric_code = ?;", (metric_code,))


def list_years_for_segment_metric(segment_code: str, metric_code: str) -> List[int]:
    """Return all fiscal years for which a *metric_code* value exists for *segment_code* (ascending order)."""
    sql = """
        SELECT DISTINCT f.fiscal_year
        FROM financials AS f
        JOIN segments AS s  ON f.segment_id = s.id
        JOIN metrics  AS m  ON f.metric_id  = m.id
        WHERE s.segment_code = ? AND m.metric_code = ?
        ORDER BY f.fiscal_year ASC;
    """
    rows = _get_rows(sql, (segment_code, metric_code))
    return [r[0] for r in rows]

# 2) Data-access utilities ----------------------------------------------------

def get_metric_value(segment_code: str, metric_code: str, fiscal_year: int) -> Optional[float]:
    """Return the numeric *value* for *metric_code* of *segment_code* in *fiscal_year*.
    If no data exists, None is returned."""
    sql = """
        SELECT f.value
        FROM financials AS f
        JOIN segments AS s ON f.segment_id = s.id
        JOIN metrics  AS m ON f.metric_id  = m.id
        WHERE s.segment_code = ? AND m.metric_code = ? AND f.fiscal_year = ?;
    """
    return _get_single_val(sql, (segment_code, metric_code, fiscal_year))

# 3) Convenience math helpers -------------------------------------------------

def compute_arithmetic_mean(values: List[float]) -> float:
    """Return arithmetic mean of *values*. Raises ValueError if list empty."""
    if not values:
        raise ValueError("Cannot compute mean of empty list")
    return sum(values) / len(values)


def round_to_nearest_int(value: float) -> int:
    """Round float to nearest integer using Python's built-in rules."""
    return int(round(value))

# 4) Distractor tool ----------------------------------------------------------

def get_random_executive_comment(fiscal_year: int) -> str:
    """Return a random executive comment for *fiscal_year* from any segment.
    This tool is entirely irrelevant for numerical calculations but might look tempting."""
    sql = "SELECT comment FROM executive_comments WHERE fiscal_year = ? ORDER BY RANDOM() LIMIT 1;"
    comment = _get_single_val(sql, (fiscal_year,))
    return comment or "No comment found."