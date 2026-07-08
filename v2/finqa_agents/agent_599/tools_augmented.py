import sqlite3
from functools import lru_cache
from typing import List, Tuple, Dict, Any

"""tools_augmented.py
~~~~~~~~~~~~~~~~~~~~~~
A richer – and intentionally more distracting – collection of helper tools that
sit on top of the *augmented* synthetic database produced by
`synthetic_db_generator_augmented.py`.

The goal of this toolkit is two-fold:
1. Supply all primitives that an agent **needs** to correctly compute the
   operating-income Return-On-Sales (ROS) for any business segment / year.
2. Provide additional, non-essential utilities so a naïve exploration strategy
   has more branches to investigate (harder search space).

NB:  All DB interactions are strictly read-only – the connection is opened with
     the `mode=ro` SQLite URI flag and cached via `lru_cache` so multiple tool
     invocations do not re-open the underlying file.
"""

DB_PATH = "synthetic_finance.db"  # Same default as the DB generator

###############################################################################
# Internal helpers (NOT exposed as tools)                                    #
###############################################################################


@lru_cache(maxsize=1)
def _get_ro_connection() -> sqlite3.Connection:
    """Return a cached *read-only* connection to the SQLite DB."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


def _fetchone(query: str, params: Tuple[Any, ...]):
    cur = _get_ro_connection().cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    return row


def _fetchall(query: str, params: Tuple[Any, ...] = ()) -> List[sqlite3.Row]:
    cur = _get_ro_connection().cursor()
    cur.execute(query, params)
    return cur.fetchall()

###############################################################################
# Core / task-relevant tools                                                 #
###############################################################################


def list_discontinued_segments() -> List[Tuple[int, str]]:
    """Return a list of all discontinued business segments.

    Returns
    -------
    List[Tuple[int, str]]
        Each tuple contains: (segment_id, segment_name) for segments where
        `is_discontinued` == 1.
    """
    rows = _fetchall(
        "SELECT segment_id, segment_name FROM Segments WHERE is_discontinued = 1 ORDER BY segment_name;"
    )
    return [(r[0], r[1]) for r in rows]


def get_segment_id_by_name(name: str) -> int:
    """Translate a human-readable segment name into its internal `segment_id`.

    Raises
    ------
    KeyError if the name is unknown.
    """
    row = _fetchone(
        "SELECT segment_id FROM Segments WHERE LOWER(segment_name) = LOWER(?)", (name,)
    )
    if row is None:
        raise KeyError(f"No segment found with name '{name}'")
    return int(row[0])


def get_segment_net_sales(segment_id: int, year: int) -> float:
    """Fetch *net sales* (in millions) for the given segment / year."""
    row = _fetchone(
        """
        SELECT net_sales_millions
        FROM   SegmentNetSales
        WHERE  segment_id = ? AND year = ?
        """,
        (segment_id, year),
    )
    if row is None:
        raise ValueError(f"No net-sales data for segment_id={segment_id} year={year}")
    return float(row[0])


def get_segment_operating_income(segment_id: int, year: int) -> float:
    """Fetch *operating income* (in millions) for the given segment / year."""
    row = _fetchone(
        """
        SELECT operating_income_millions
        FROM   SegmentOperatingIncome
        WHERE  segment_id = ? AND year = ?
        """,
        (segment_id, year),
    )
    if row is None:
        raise ValueError(
            f"No operating-income data for segment_id={segment_id} year={year}")
    return float(row[0])


def compute_return_on_sales(operating_income: float, net_sales: float, precision: int = 1) -> str:
    """Compute Return-On-Sales and format as a percentage string.

    Parameters
    ----------
    operating_income : float
        Same units as `net_sales` (millions USD in this DB).
    net_sales : float
        Same units as `operating_income`.
    precision : int, default 1
        Number of decimal places.

    Returns
    -------
    str
        e.g. "13.8%"
    """
    if net_sales == 0:
        raise ZeroDivisionError("Net sales cannot be zero when computing ROS.")
    ros_val = round((operating_income / net_sales) * 100, precision)
    return f"{ros_val}%"

###############################################################################
# Supplementary / distractor tools                                           #
###############################################################################


def get_segment_assets(segment_id: int, year: int) -> float:
    """Return total assets (in millions) for a segment/year.

    This metric is *irrelevant* for computing ROS, but is useful as noise.
    """
    row = _fetchone(
        "SELECT total_assets_millions FROM SegmentAssets WHERE segment_id = ? AND year = ?",
        (segment_id, year),
    )
    if row is None:
        raise ValueError("Assets not found for the provided identifiers.")
    return float(row[0])


def list_all_segments() -> List[Dict[str, Any]]:
    """Return dictionaries with meta-information about *every* segment.

    Each dict has keys: segment_id, segment_name, is_discontinued, discontinued_year
    """
    rows = _fetchall("SELECT * FROM Segments ORDER BY segment_id;")
    # Map SQLite rows → dict for ergonomic consumption.
    cols = [c[0] for c in _get_ro_connection().cursor().description] if rows else []
    if cols:
        return [dict(zip(cols, r)) for r in rows]
    else:
        # Older SQLite version w/o .description until a query is executed again.
        return [
            {
                "segment_id": r[0],
                "segment_name": r[1],
                "is_discontinued": r[2],
                "discontinued_year": r[3],
            }
            for r in rows
        ]


def compute_percentage(numerator: float, denominator: float, precision: int = 2) -> str:
    """Generic % computation helper (distractor – overlaps with compute_return_on_sales)."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero for percentage computation.")
    val = round((numerator / denominator) * 100, precision)
    return f"{val}%"