import sqlite3
from typing import List, Tuple, Union

"""
Augmented Tools Library
----------------------
These helper functions provide a *layer of abstraction* on top of the
`synthetic_finance.db` SQLite database created by
`synthetic_db_generator_augmented.py`.

The collection purposefully exposes information in *small pieces* so that an
agent has to perform several hops / calls to obtain the final
answer (percentage share of **Food and Ingredients** net-sales in FY-2005).

Each function contains a concise docstring so that a language–model agent can
understand its behaviour.
"""

_DB_PATH: str = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _fetch_one(sql: str, params: Tuple) -> Union[int, str, None]:
    """Run a query that is expected to return a single scalar cell."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


def _fetch_all(sql: str, params: Tuple = ()) -> List[Tuple]:
    """Run a query and fetch *all* rows."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def get_segment_id(segment_name: str) -> int:
    """
    Look-up the internal `id` of a reporting segment.

    Args:
        segment_name: Human-readable segment label (case-insensitive).

    Returns:
        Integer primary-key ID.
    """
    sql = "SELECT id FROM segments WHERE LOWER(name)=LOWER(?) LIMIT 1;"
    seg_id = _fetch_one(sql, (segment_name,))
    if seg_id is None:
        raise ValueError(f"Segment '{segment_name}' not found in database.")
    return seg_id


def get_available_regions_for_segment_year(segment_name: str, fiscal_year: int) -> List[str]:
    """
    List every geographic region for which *regional* net-sales data is stored
    for a given segment / fiscal year.
    """
    seg_id = get_segment_id(segment_name)
    sql = (
        "SELECT DISTINCT region FROM regional_segment_sales "
        "WHERE segment_id=? AND fiscal_year=? ORDER BY region;"
    )
    rows = _fetch_all(sql, (seg_id, fiscal_year))
    return [r[0] for r in rows]


def get_segment_region_net_sales(segment_name: str, fiscal_year: int, region: str) -> int:
    """
    Fetch net-sales (in millions USD) for **one** region of a segment in a
    particular fiscal year.
    """
    seg_id = get_segment_id(segment_name)
    sql = (
        "SELECT net_sales_mn FROM regional_segment_sales "
        "WHERE segment_id=? AND fiscal_year=? AND LOWER(region)=LOWER(?) LIMIT 1;"
    )
    value = _fetch_one(sql, (seg_id, fiscal_year, region))
    if value is None:
        raise ValueError(
            f"No sales data for segment '{segment_name}', region '{region}', FY {fiscal_year}."
        )
    return value


def get_company_total_net_sales(fiscal_year: int) -> int:
    """Return *company-wide* total net-sales for the given fiscal year."""
    sql = (
        "SELECT amount_mn FROM company_financials "
        "WHERE metric='net_sales' AND fiscal_year=? LIMIT 1;"
    )
    total = _fetch_one(sql, (fiscal_year,))
    if total is None:
        raise ValueError(f"Total net-sales not recorded for FY {fiscal_year}.")
    return total


def calculate_percentage(part: int, whole: int, decimals: int = 0) -> str:
    """
    Compute `part / whole × 100`, rounded to the desired number of `decimals`.

    Returns the value as a string suffixed by the percent sign – e.g. "26%".
    """
    if whole == 0:
        raise ZeroDivisionError("Argument 'whole' must be non-zero.")
    pct = round((part / whole) * 100, decimals)
    if decimals == 0:
        pct = int(pct)  # drop trailing .0
    return f"{pct}%"

# ---------------------------------------------------------------------------
# Additional *decoy* helpers (not required for the final answer)
# ---------------------------------------------------------------------------

def get_segment_category(segment_name: str) -> str:
    """Return the business category label assigned to a segment (core / etc.)."""
    sql = "SELECT category FROM segments WHERE LOWER(name)=LOWER(?) LIMIT 1;"
    cat = _fetch_one(sql, (segment_name,))
    if cat is None:
        raise ValueError(f"Unknown segment '{segment_name}'.")
    return cat


def get_total_sales_for_region(region: str, fiscal_year: int) -> int:
    """
    Aggregate *all segments'* sales for a single region in a given year.
    Purely informational – **not** needed to solve the core task.
    """
    sql = (
        "SELECT SUM(net_sales_mn) FROM regional_segment_sales "
        "WHERE LOWER(region)=LOWER(?) AND fiscal_year=?;"
    )
    total = _fetch_one(sql, (region, fiscal_year))
    return 0 if total is None else total
