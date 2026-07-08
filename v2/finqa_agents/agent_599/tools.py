import sqlite3
from functools import lru_cache

DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py

# -----------------------------------------------------------------------------
# Helper to get a read-only connection (cached so that multiple tool calls do
# not re-open the database every time).
# -----------------------------------------------------------------------------


@lru_cache(maxsize=1)
def _get_connection():
    """Return a cached SQLite connection to the synthetic finance DB (read-only)."""
    # Open in read-only mode to ensure tools cannot mutate the DB.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# -----------------------------------------------------------------------------
# TOOL 1
# -----------------------------------------------------------------------------

def get_glass_segment_net_sales(year: int) -> float:
    """Return net sales (in millions of USD) for the discontinued glass segment for the given year.

    Parameters
    ----------
    year : int
        Calendar year (e.g., 2017)

    Returns
    -------
    float
        Net sales expressed in millions of USD.
    """
    cur = _get_connection().cursor()
    cur.execute(
        """
        SELECT net_sales_millions
        FROM   GlassSegmentFinancials
        WHERE  year = ?
        """,
        (year,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No net-sales data for year {year} in glass segment.")
    return float(row[0])


# -----------------------------------------------------------------------------
# TOOL 2
# -----------------------------------------------------------------------------

def get_glass_segment_operating_income(year: int) -> float:
    """Return income from operations (in millions of USD) for the discontinued glass segment for the given year.

    Parameters
    ----------
    year : int
        Calendar year (e.g., 2017)

    Returns
    -------
    float
        Income from operations expressed in millions of USD.
    """
    cur = _get_connection().cursor()
    cur.execute(
        """
        SELECT income_from_ops_millions
        FROM   GlassSegmentFinancials
        WHERE  year = ?
        """,
        (year,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No operating-income data for year {year} in glass segment.")
    return float(row[0])


# -----------------------------------------------------------------------------
# TOOL 3 (utility) – purely computational, no DB access
# -----------------------------------------------------------------------------

def compute_return_on_sales(operating_income: float, net_sales: float, precision: int = 1) -> str:
    """Compute operating income return on sales (ROS) as a percentage string.

    The function divides `operating_income` by `net_sales`, multiplies by 100 to
    get a percentage and rounds the result to the specified decimal precision.

    Parameters
    ----------
    operating_income : float
        Income from operations (same units as `net_sales`).
    net_sales : float
        Net sales (same units as `operating_income`).
    precision : int, default 1
        Number of decimal digits to keep.

    Returns
    -------
    str
        ROS percentage string with a trailing percent sign, e.g., "13.8%".
    """
    if net_sales == 0:
        raise ZeroDivisionError("Net sales cannot be zero when computing ROS.")
    ros_value = round((operating_income / net_sales) * 100, precision)
    return f"{ros_value}%"