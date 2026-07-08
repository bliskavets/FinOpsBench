import sqlite3
from typing import List, Optional

# -------------------------------------------------------
# Configuration
# -------------------------------------------------------
DB_PATH = "synthetic_finance.db"  # The DB file produced by synthetic_db_generator_augmented.py


# -------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# -------------------------------------------------------

def _fetch_one(query: str, params: tuple = ()) -> Optional[tuple]:
    """Run a SELECT that should return at most one row."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        return cur.fetchone()
    finally:
        conn.close()


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    """Run a SELECT that returns all rows."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

# -------------------------------------------------------
# Public Tools (to be used by the agent)
# -------------------------------------------------------


def list_segments() -> List[str]:
    """
    Return the names of all business segments for which financial information is recorded.
    Example:
        >>> list_segments()
        ['Electronic Systems', 'Aeronautics', 'Space Systems']
    """
    rows = _fetch_all("SELECT name FROM segments ORDER BY name;")
    return [r[0] for r in rows]


def get_segment_id(segment_name: str) -> int:
    """
    Obtain the internal identifier for a segment given its name.  An error is raised if the
    name is not found.
    """
    row = _fetch_one("SELECT segment_id FROM segments WHERE name = ?;", (segment_name,))
    if row is None:
        raise ValueError(f"Segment '{segment_name}' not found in database")
    return row[0]


def list_available_years_for_segment(segment_name: str) -> List[int]:
    """
    List fiscal years for which any metric is available for the specified segment.
    This can help discover valid years prior to requesting a particular metric.
    """
    seg_id = get_segment_id(segment_name)
    rows = _fetch_all(
        "SELECT DISTINCT year FROM financial_metrics WHERE segment_id = ? ORDER BY year;",
        (seg_id,),
    )
    return [r[0] for r in rows]


def get_segment_metric_value(segment_name: str, year: int, metric_name: str) -> int:
    """
    Retrieve the numeric value for a given metric (e.g. 'net_sales', 'operating_profit')
    at the segment level.
    All numbers are stored as integers representing USD millions.
    Example:
        >>> get_segment_metric_value('Electronic Systems', 2009, 'operating_profit')
        1660
    """
    seg_id = get_segment_id(segment_name)
    row = _fetch_one(
        """
        SELECT value FROM financial_metrics
        WHERE segment_id = ? AND year = ? AND metric_name = ?;
        """,
        (seg_id, year, metric_name),
    )
    if row is None:
        raise ValueError(
            f"Metric '{metric_name}' for segment '{segment_name}' in {year} is not available"
        )
    return row[0]


def list_business_lines_in_segment(segment_name: str) -> List[str]:
    """
    Return the list of business-line codes that belong to the provided segment.
    Example:
        >>> list_business_lines_in_segment('Electronic Systems')
        ['MS2', 'MFC', 'GTL']
    """
    seg_id = get_segment_id(segment_name)
    rows = _fetch_all(
        "SELECT code FROM business_lines WHERE segment_id = ? ORDER BY code;",
        (seg_id,),
    )
    return [r[0] for r in rows]


def get_line_metric_value(line_code: str, year: int, metric_name: str) -> int:
    """
    Retrieve a metric value (in USD millions) for a specific business line identified by its code.
    For example, to obtain the 2009 net sales of the MFC line inside Electronic Systems:
        >>> get_line_metric_value('MFC', 2009, 'net_sales')  # returns 5000
    """
    # Resolve line_id from code
    row = _fetch_one("SELECT line_id FROM business_lines WHERE code = ?;", (line_code,))
    if row is None:
        raise ValueError(f"Business line with code '{line_code}' not found")
    line_id = row[0]

    row = _fetch_one(
        """
        SELECT value FROM line_financials
        WHERE line_id = ? AND year = ? AND metric_name = ?;
        """,
        (line_id, year, metric_name),
    )
    if row is None:
        raise ValueError(
            f"Metric '{metric_name}' for line '{line_code}' in {year} is not available"
        )
    return row[0]


# -------------------------------------------------------
# Convenience (yet optional) multi-hop helper tools
# -------------------------------------------------------


def sum_line_metric_for_segment(segment_name: str, year: int, metric_name: str) -> int:
    """
    Compute the aggregate of a metric across all business lines in the given segment.
    Although the figure can also be obtained directly from `get_segment_metric_value`,
    this helper demonstrates that multiple reasoning paths exist.
    """
    total = 0
    for code in list_business_lines_in_segment(segment_name):
        total += get_line_metric_value(code, year, metric_name)
    return total
