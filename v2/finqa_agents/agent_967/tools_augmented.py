import sqlite3
from typing import Dict, List, Optional

"""
A collection of higher-level helper functions ("tools") that an LLM agent can
invoke in order to retrieve financial data from the *augmented* synthetic
SQLite database created by `synthetic_db_generator_augmented.py`.

The schema purposely separates segments, metrics and the numeric facts into
three different tables.  Therefore, solving a query such as
"What is the operating profit margin for the Theme Parks segment in 2014?"
requires multiple hops:

1) Resolve the segment id from its human-readable name ("Theme Parks").
2) Resolve the metric ids for both revenue and operating income before D&A.
3) Look-up the numerical values for the (year, segment_id, metric_id)
   combinations.
4) Combine the raw figures into the requested derived metric (percentage).

Some additional convenience and exploratory tools are included on purpose to
increase the branching factor of the search space.  They are *not* required to
find the answer but could distract a poorly designed agent.
"""

DB_PATH = "synthetic_finance.db"  # All tools assume the DB is located here

# ---------------------------------------------------------------------------
# Low-level helpers
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Internal helper that executes a scalar SELECT and returns the first column."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# ---------------------------------------------------------------------------
# Public tools exposed to the agent
# ---------------------------------------------------------------------------

def get_segment_id(segment_name: str) -> int:
    """Return the internal numeric id for a business segment given its name.

    Example: get_segment_id("Theme Parks") -> 1
    """
    query = "SELECT id FROM segments WHERE name = ?;"
    sid = _fetch_single_value(query, (segment_name,))
    if sid is None:
        raise ValueError(f"Unknown segment name: {segment_name}")
    return int(sid)


def get_metric_id(metric_name: str) -> int:
    """Return the internal numeric id for a metric given its name.

    Example: get_metric_id("revenue") -> 1
    """
    query = "SELECT id FROM metrics WHERE name = ?;"
    mid = _fetch_single_value(query, (metric_name,))
    if mid is None:
        raise ValueError(f"Unknown metric name: {metric_name}")
    return int(mid)


def fetch_financial_value(year: int, segment_id: int, metric_id: int) -> float:
    """Return the numeric value for a specific (year, segment, metric) triple.

    All figures are expressed in *millions of USD* where applicable (as per the
    original SEC filing).
    """
    query = (
        "SELECT value FROM financials "
        "WHERE year = ? AND segment_id = ? AND metric_id = ?;"
    )
    val = _fetch_single_value(query, (year, segment_id, metric_id))
    if val is None:
        raise ValueError(
            f"No data found for year={year}, segment_id={segment_id}, metric_id={metric_id}"
        )
    return float(val)


def calculate_percentage(numerator: float, denominator: float, round_to_whole: bool = True) -> str:
    """Return numerator/denominator as a percentage string.

    If `round_to_whole` is True, the result is rounded to the nearest whole
    number and suffixed with '%'.  Otherwise the value keeps two decimals.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when calculating a percentage.")

    pct = (numerator / denominator) * 100
    if round_to_whole:
        pct = round(pct)
        return f"{pct}%"
    return f"{pct:.2f}%"

# ---------------------------------------------------------------------------
# Exploratory / distractor tools (not strictly required for the answer)
# ---------------------------------------------------------------------------

def list_segments() -> List[str]:
    """Return the names of all business segments present in the database."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM segments ORDER BY name;")
    names = [r[0] for r in cur.fetchall()]
    conn.close()
    return names


def list_metrics() -> List[str]:
    """Return the names of all metrics present in the database."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM metrics ORDER BY name;")
    names = [r[0] for r in cur.fetchall()]
    conn.close()
    return names


def get_all_metrics_for_segment(year: int, segment_name: str) -> Dict[str, float]:
    """Return a mapping {metric_name: value} for every metric reported for
    the requested segment and year.  Useful for data exploration but not
    strictly required to compute a single ratio.
    """
    sid = get_segment_id(segment_name)
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT m.name, f.value
        FROM financials AS f
        JOIN metrics AS m ON f.metric_id = m.id
        WHERE f.year = ? AND f.segment_id = ?;
        """,
        (year, sid),
    )
    out = {name: float(val) for name, val in cur.fetchall()}
    conn.close()
    return out