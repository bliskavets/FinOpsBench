import sqlite3
from typing import Optional

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DB_PATH = "synthetic_finance.db"  # Default path for the SQLite database


# ---------------------------------------------------------------------------
# Low-level helper (not exposed to the agent directly)
# ---------------------------------------------------------------------------

def _query_single_value(year: int, metric: str) -> Optional[float]:
    """Return the numeric value stored for the given (year, metric).

    Parameters
    ----------
    year : int
        The fiscal/calendar year (e.g., 2012).
    metric : str
        The canonical metric name as stored in the DB (e.g.,
        "tier1_common_basel_i").

    Returns
    -------
    Optional[float]
        The metric value if found, otherwise ``None``.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value
            FROM financial_metrics
            WHERE year = ? AND metric = ?
            LIMIT 1;
            """,
            (year, metric),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tools available to the agent
# ---------------------------------------------------------------------------

def get_tier1_common_basel_i(year: int) -> float:
    """Return JPMorgan Chase's Tier-1 Common capital under Basel I rules.

    Example
    -------
    >>> get_tier1_common_basel_i(2012)
    140342.0
    """
    value = _query_single_value(year, "tier1_common_basel_i")
    if value is None:
        raise ValueError(f"Tier-1 Common Basel I value for {year} not found.")
    return value


def get_aoci_adjustments_afs_pension_opeb(year: int) -> float:
    """Return the AOCI adjustments related to AFS securities & pension/OPEB plans.

    This corresponds to the row "adjustments related to aoci for afs securities
    and defined benefit pension and opeb plans" in the original disclosure.
    """
    value = _query_single_value(year, "adjustments_aoci_afs_pension_opeb")
    if value is None:
        raise ValueError(
            f"AOCI adjustments for AFS/Pension/OPEB for {year} not found."
        )
    return value


def compute_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """Return ``part / whole`` as a percentage string rounded to ``decimals``.

    The function is generic and can be used for any percentage computation.

    Example
    -------
    >>> compute_percentage(50, 200)
    '25.0%'
    """
    if whole == 0:
        raise ZeroDivisionError("`whole` must be non-zero to compute percentage.")
    pct = round(part / whole * 100, decimals)
    return f"{pct}%"