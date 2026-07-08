import sqlite3
from typing import List, Tuple

"""
Augmented Toolset (Step 6)
-------------------------
These helper functions expose *high-level* domain concepts on top of the
richer database produced by `synthetic_db_generator_augmented.py`.

The design goal is to force an agent to perform several reasoning hops:
  • discover the relevant business segment ("Consumer Packaging")
  • enumerate all regions that contribute to that segment in 2014
  • fetch each regional sales figure (which may be denominated in various
    currencies)
  • convert those figures to USD using the appropriate FX rate for the year
  • aggregate totals and compute the desired percentage

Only abstractions necessary for the correct reasoning chain are provided.
Raw SQL access is *not* exposed.
"""

DB_PATH = "synthetic_finance.db"  # default location generated earlier

###############################################################################
# Internal helpers (not meant to be used directly by the agent)              #
###############################################################################

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetch_one(query: str, params: Tuple = ()):  # returns single scalar value
    rows = _fetchall(query, params)
    if not rows:
        raise ValueError(f"No record found for query={query} params={params}")
    return rows[0][0]

###############################################################################
# Public tools                                                                #
###############################################################################

def list_business_segments() -> List[str]:
    """Return the list of business segment names available in the database."""
    q = "SELECT name FROM segments ORDER BY name;"
    return [row[0] for row in _fetchall(q)]


def list_regions_for_segment_year(segment: str, year: int) -> List[str]:
    """List all regions that have sales data for a given segment and year."""
    q = (
        "SELECT DISTINCT r.name "
        "FROM sales s JOIN segments sgm ON sgm.segment_id = s.segment_id "
        "JOIN regions r ON r.region_id = s.region_id "
        "WHERE sgm.name = ? AND s.year = ? "
        "ORDER BY r.name;"
    )
    return [row[0] for row in _fetchall(q, (segment, year))]


def get_segment_region_sales_raw(segment: str, region: str, year: int) -> Tuple[float, str]:
    """Return (amount_in_million, currency) for a segment/region/year.

    Example: get_segment_region_sales_raw("Consumer Packaging", "Europe", 2014)
             -> (640.0, "EUR")
    """
    q = (
        "SELECT s.amount_million, s.currency "
        "FROM sales s "
        "JOIN segments seg  ON seg.segment_id  = s.segment_id "
        "JOIN regions  reg  ON reg.region_id  = s.region_id "
        "WHERE seg.name = ? AND reg.name = ? AND s.year = ?;"
    )
    return _fetchall(q, (segment, region, year))[0]


def convert_to_usd(amount_million: float, currency: str, year: int) -> float:
    """Convert an amount from the given currency to USD using the yearly FX rate."""
    if currency.upper() == "USD":
        return amount_million  # short-circuit

    rate_q = "SELECT to_usd FROM currency_rates WHERE currency = ? AND year = ?;"
    fx_rate = _fetch_one(rate_q, (currency.upper(), year))
    return amount_million * fx_rate


def compute_percentage(part: float, whole: float) -> int:
    """Utility to compute percentage rounded to the nearest whole number."""
    if whole == 0:
        raise ValueError("Whole cannot be zero")
    return int(round((part / whole) * 100))

###############################################################################
# Distraction / optional convenience tools                                    #
###############################################################################

def get_segment_total_sales_native(segment: str, year: int) -> List[Tuple[str, float]]:
    """Return list of (currency, summed_amount_million) for the segment.

    Provided as a convenience but *requires* the agent to still handle
    currency conversion if multiple currencies appear.
    """
    q = (
        "SELECT currency, SUM(amount_million) "
        "FROM sales s JOIN segments seg ON seg.segment_id = s.segment_id "
        "WHERE seg.name = ? AND s.year = ? "
        "GROUP BY currency;"
    )
    return [(row[0], row[1]) for row in _fetchall(q, (segment, year))]


def list_all_regions() -> List[str]:
    """Return all regions present in the system (useful but noisy)."""
    return [row[0] for row in _fetchall("SELECT name FROM regions ORDER BY name;")]
