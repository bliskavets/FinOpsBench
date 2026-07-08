import sqlite3
from pathlib import Path
from typing import List, Union, Tuple, Optional
import random

"""
Augmented toolset for the synthetic finance environment.
All functions below represent individual *tools* that can be exposed to an
agent.  They hide the underlying SQL layer and provide human-readable helper
capabilities that can be chained together to solve the target task as well as
several distractor tasks.

Every tool **must** remain deterministic (except the explicitly marked fun
fact helper) so that unit-tests remain stable.
"""

###############################################################################
#                               Configuration                                 #
###############################################################################

_DB_PATH = Path("synthetic_finance.db")

###############################################################################
#                            Low-level SQL helpers                             #
###############################################################################

def _fetch_one(query: str, params: Tuple = ()) -> Optional[Union[int, float, str]]:
    """Execute *query* expecting a single scalar result."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Execute *query* returning a full result-set."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
#                               Public tools                                  #
###############################################################################

# ---------------------------------------------------------------------------
# Discovery helpers                                                           
# ---------------------------------------------------------------------------

def list_business_segments() -> List[str]:
    """Return the names of all business segments in the database."""
    rows = _fetch_all("SELECT segment_name FROM segments ORDER BY segment_name")
    return [r[0] for r in rows]


def get_segment_id_by_name(segment_name: str) -> int:
    """Translate a human readable *segment_name* to its internal ID."""
    seg_id = _fetch_one(
        "SELECT segment_id FROM segments WHERE segment_name = ?", (segment_name,)
    )
    if seg_id is None:
        raise ValueError(f"Unknown business segment: {segment_name}")
    return int(seg_id)

# ---------------------------------------------------------------------------
# Fiscal-year exploration helpers                                             
# ---------------------------------------------------------------------------

def list_fiscal_years_for_segment(
    segment_id: int,
    start_year: Optional[int] = None,
    end_year: Optional[int] = None,
) -> List[int]:
    """Return ascending list of fiscal years that contain data for *segment_id*."""
    if start_year is None:
        start_year = 0
    if end_year is None:
        end_year = 9999
    rows = _fetch_all(
        """
        SELECT fiscal_year FROM segment_financials
        WHERE segment_id = ? AND fiscal_year BETWEEN ? AND ?
        ORDER BY fiscal_year
        """,
        (segment_id, start_year, end_year),
    )
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# Metric readers                                                              
# ---------------------------------------------------------------------------

def get_operating_margin(segment_id: int, fiscal_year: int) -> float:
    """
    Retrieve the operating margin (percent) for the given (*segment_id*, *fiscal_year*).
    """
    margin = _fetch_one(
        """
        SELECT operating_margin FROM segment_financials
        WHERE segment_id = ? AND fiscal_year = ?
        """,
        (segment_id, fiscal_year),
    )
    if margin is None:
        raise ValueError(
            f"No operating margin found for segment_id={segment_id} year={fiscal_year}"
        )
    return float(margin)


def get_net_sales(segment_id: int, fiscal_year: int) -> float:
    """Return net sales (millions USD).  Mostly a distractor for this task."""
    sales = _fetch_one(
        "SELECT net_sales FROM segment_financials WHERE segment_id = ? AND fiscal_year = ?",
        (segment_id, fiscal_year),
    )
    if sales is None:
        raise ValueError("Missing net sales data.")
    return float(sales)


def get_backlog(segment_id: int, fiscal_year: int) -> float:
    """Return year-end backlog (millions USD).  Used in an alternative path."""
    backlog = _fetch_one(
        "SELECT backlog_year_end FROM segment_financials WHERE segment_id = ? AND fiscal_year = ?",
        (segment_id, fiscal_year),
    )
    if backlog is None:
        raise ValueError("Missing backlog data.")
    return float(backlog)

# ---------------------------------------------------------------------------
# Aggregation utilities                                                       
# ---------------------------------------------------------------------------

def average(values: List[float]) -> float:
    """Arithmetic mean of a non-empty *values* list."""
    if not values:
        raise ValueError("Cannot compute average of empty list.")
    return sum(values) / len(values)

# ---------------------------------------------------------------------------
# Convenience multi-row fetchers (optional but handy)                         
# ---------------------------------------------------------------------------

def get_operating_margins_bulk(segment_id: int, years: List[int]) -> List[float]:
    """Return list of operating margins for *segment_id* over *years* (ordered)."""
    margins = [get_operating_margin(segment_id, y) for y in years]
    return margins

# ---------------------------------------------------------------------------
# Pure distractor/fun tool                                                    
# ---------------------------------------------------------------------------

def random_financial_tip() -> str:
    """Return a random (irrelevant) financial tip – distractor for the agent."""
    tips = [
        "Always diversify your portfolio!",
        "Remember to rebalance your 401(k) annually.",
        "Past performance is not indicative of future results.",
        "Dollar-cost averaging can reduce the impact of volatility.",
    ]
    return random.choice(tips)
