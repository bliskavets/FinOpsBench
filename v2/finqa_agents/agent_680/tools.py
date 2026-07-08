import sqlite3
from typing import Optional

# ---------------------------------------------------------------------------
# tools.py
# ---------------------------------------------------------------------------
# A curated set of domain-specific helper functions (“tools”) that an agent can
# invoke at a higher semantic level than raw SQL.  Each tool performs one small
# well-defined task so that the agent needs to compose multiple calls – thus
# creating a multi-hop reasoning challenge.
#
# The tools operate on the SQLite database produced by synthetic_db_generator.py
# (or its augmented version).  By default the database file is expected to be
# called `synthetic_finance.db` and live in the current working directory.
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"

# ---- low-level internal util -------------------------------------------------

def _fetch_one(query: str, params: tuple) -> Optional[tuple]:
    """Internal helper that executes *query* with *params* and returns the first
    row (or None).  NOT exposed to the agent so as to avoid raw-SQL tooling."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row

# ---- public tools -----------------------------------------------------------

def get_third_party_sales(segment: str, year: int) -> float:
    """
    Retrieve the *third-party sales* figure (in USD millions) for the requested
    *segment* and *year*.
    Example usage:
        >>> get_third_party_sales("engineered products and solutions", 2015)
        5342.0
    """
    row = _fetch_one(
        """
        SELECT amount FROM segment_sales
        WHERE segment = ? AND year = ? AND metric = 'third_party_sales'
        """,
        (segment.lower(), year),
    )
    if row is None:
        raise ValueError("No sales data found for the given segment/year")
    return float(row[0])


def get_end_market_share(segment: str, market: str) -> float:
    """
    Return the percentage share (e.g. 70.0 for 70 %) of *segment* sales that are
    attributable to a specific end *market*.
    Example:
        >>> get_end_market_share("engineered products and solutions", "aerospace")
        70.0
    """
    row = _fetch_one(
        """
        SELECT share_percentage FROM segment_market_share
        WHERE segment = ? AND market = ?
        """,
        (segment.lower(), market.lower()),
    )
    if row is None:
        raise ValueError("No market-share data found for the given inputs")
    return float(row[0])


def calculate_value_of_percentage(base_amount: float, percentage: float) -> float:
    """
    A utility to convert a *percentage* of *base_amount* into an absolute value.
    Both inputs can be floats.  The function simply returns
        base_amount * (percentage / 100.0)
    Provided as a separate tool so that an agent has to chain calls:
        1) obtain the base amount via get_third_party_sales
        2) obtain the percentage via get_end_market_share
        3) convert using calculate_value_of_percentage
    """
    return base_amount * (percentage / 100.0)


# A convenience aggregation tool (one-hop) that combines the previous two steps
# is *NOT* provided intentionally — we want the multi-hop reasoning to remain
# necessary.
