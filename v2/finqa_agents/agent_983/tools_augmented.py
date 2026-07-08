import os
import sqlite3
import statistics
from typing import List, Tuple, Optional

"""
Augmented set of domain-specific tools built on top of the *augmented* synthetic
finance database produced by `synthetic_db_generator_augmented.py`.

The schema (summarised):

segments(id PK, name UNIQUE)
yearly_financial_summary(id, segment_id FK, year, net_sales, operating_profit, backlog)
quarterly_financials(id, segment_id FK, year, quarter, net_sales, operating_profit)
metric_notes(metric_name PK, description)

Only the quarterly_financials table contains Aeronautics data for 2013-2015; an
agent therefore has to aggregate quarter-level rows to obtain the yearly
operating margin.
"""

# ---------------------------------------------------------------------------
# SQLite connection helper
# ---------------------------------------------------------------------------
DB_PATH = os.environ.get("FINANCE_DB_PATH", "synthetic_finance.db")

def _connect():
    """Open *read-only* connection to the finance database."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Helper – obtain internal segment id (not exposed as a tool; used by tools).
# ---------------------------------------------------------------------------

def _segment_id(segment_name: str) -> int:
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM segments WHERE name = ?", (segment_name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown segment name: {segment_name}")
    return row[0]

# ---------------------------------------------------------------------------
# TOOL 1 – Discover which years have quarterly data for a given segment.
# ---------------------------------------------------------------------------

def list_years_with_quarterly_data(segment_name: str, start_year: int, end_year: int) -> List[int]:
    """Return all *distinct* fiscal years that have **quarter-level** entries
    for *segment_name* between *start_year* and *end_year* inclusive."""
    sid = _segment_id(segment_name)
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT year
            FROM quarterly_financials
            WHERE segment_id = ? AND year BETWEEN ? AND ?
            ORDER BY year
            """,
            (sid, start_year, end_year),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# TOOL 2 – Total net sales for a given year & segment (aggregated from quarters)
# ---------------------------------------------------------------------------

def get_total_net_sales(segment_name: str, year: int) -> float:
    """Return *annual* net sales for *segment_name* in *year* calculated as the
    sum of the four quarters."""
    sid = _segment_id(segment_name)
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT SUM(net_sales) FROM quarterly_financials WHERE segment_id = ? AND year = ?",
            (sid, year),
        )
        (total,) = cur.fetchone()
    if total is None:
        raise ValueError(f"No quarterly net-sales data for {segment_name} in {year}")
    return float(total)

# ---------------------------------------------------------------------------
# TOOL 3 – Total operating profit for a given year & segment
# ---------------------------------------------------------------------------

def get_total_operating_profit(segment_name: str, year: int) -> float:
    """Return *annual* operating profit for *segment_name* in *year* aggregated
    from the quarterly rows."""
    sid = _segment_id(segment_name)
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT SUM(operating_profit) FROM quarterly_financials WHERE segment_id = ? AND year = ?",
            (sid, year),
        )
        (total,) = cur.fetchone()
    if total is None:
        raise ValueError(f"No quarterly operating-profit data for {segment_name} in {year}")
    return float(total)

# ---------------------------------------------------------------------------
# TOOL 4 – Compute operating margin from totals
# ---------------------------------------------------------------------------

def compute_operating_margin(total_net_sales: float, total_operating_profit: float) -> float:
    """Return the operating margin in **percentage terms** (e.g. 11.1) rounded to
    one decimal place, calculated as operating_profit / net_sales * 100."""
    if total_net_sales == 0:
        raise ZeroDivisionError("Net sales is zero – cannot compute margin.")
    margin = (total_operating_profit / total_net_sales) * 100
    return round(margin, 1)

# ---------------------------------------------------------------------------
# TOOL 5 – Generic average helper (useful across tasks)
# ---------------------------------------------------------------------------

def calculate_average(values: List[float]) -> float:
    """Return arithmetic mean of *values* rounded to one decimal place."""
    if not values:
        raise ValueError("Empty list supplied to calculate_average().")
    return round(statistics.mean(values), 1)

# ---------------------------------------------------------------------------
# Distractor TOOL 6 – Get yearly summary metric (may return NULL for Aeronautics)
# ---------------------------------------------------------------------------

def get_yearly_summary_metric(segment_name: str, year: int, metric_name: str) -> Optional[float]:
    """Return the value of *metric_name* (e.g. 'operating_profit') from
    yearly_financial_summary for the requested *segment_name*/*year* pair.
    Note: For Aeronautics between 2013-2015 this will return *None* because
    those rows are intentionally absent; this tool can therefore lead an agent
    down a dead-end if used indiscriminately."""
    if metric_name not in {"net_sales", "operating_profit", "backlog"}:
        raise ValueError("Unsupported metric – choose net_sales, operating_profit or backlog")
    sid = _segment_id(segment_name)
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            f"SELECT {metric_name} FROM yearly_financial_summary WHERE segment_id = ? AND year = ?",
            (sid, year),
        )
        row = cur.fetchone()
    return None if row is None else row[0]

# ---------------------------------------------------------------------------
# Distractor TOOL 7 – Fetch descriptive blurbs for metric names
# ---------------------------------------------------------------------------

def get_metric_description(metric_name: str) -> str:
    """Return the textual description of a financial metric from *metric_notes*."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT description FROM metric_notes WHERE metric_name = ?", (metric_name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No description found for metric '{metric_name}'.")
    return row[0]

# ---------------------------------------------------------------------------
# Mapping for automatic registration by smolagents / test harness
# ---------------------------------------------------------------------------
TOOLS = {
    "list_years_with_quarterly_data": list_years_with_quarterly_data,
    "get_total_net_sales": get_total_net_sales,
    "get_total_operating_profit": get_total_operating_profit,
    "compute_operating_margin": compute_operating_margin,
    "calculate_average": calculate_average,
    # Distractor tools
    "get_yearly_summary_metric": get_yearly_summary_metric,
    "get_metric_description": get_metric_description,
}