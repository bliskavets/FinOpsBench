import os
import sqlite3
from typing import Optional

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Low-level internal helper (not meant to be exposed to the agent)
# ---------------------------------------------------------------------------

def _fetch_metric(year: int, metric_key: str) -> Optional[int]:
    """Internal helper that reads the requested metric from the SQLite DB.

    Parameters
    ----------
    year : int
        Reporting year (e.g., 2013).
    metric_key : str
        The canonical key stored in the database (all lowercase, underscore-separated).

    Returns
    -------
    Optional[int]
        The metric value (in millions of USD) or ``None`` if the metric was
        not found for the provided year.
    """
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{DB_PATH}'. "
            "Make sure to run the database generator first."
        )

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
          FROM capital_metrics
         WHERE year = ? AND metric_name = ?
        """,
        (year, metric_key),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# ---------------------------------------------------------------------------
# Tools exposed to the agent
# ---------------------------------------------------------------------------

def get_basel_i_tier1_common_capital(year: int) -> int:
    """Return Basel I Tier 1 Common Capital for the requested year.

    Parameters
    ----------
    year : int
        Reporting year (e.g., 2013).

    Returns
    -------
    int
        The Basel I Tier 1 Common Capital *in millions of USD*.
    """
    metric_key = "basel_i_tier1_common_capital"
    result = _fetch_metric(year, metric_key)
    if result is None:
        raise ValueError(
            f"Basel I Tier 1 Common Capital not found for year {year}."
        )
    return result


def get_estimated_basel_iii_transitional_tier1_common_capital(year: int) -> int:
    """Return the *estimated* Basel III transitional Tier 1 Common Capital for the given year.

    This corresponds to the capital measure calculated *with 2014 phase-ins*.

    Parameters
    ----------
    year : int
        Reporting year (e.g., 2013).

    Returns
    -------
    int
        The estimated Basel III transitional Tier 1 Common Capital *in millions of USD*.
    """
    metric_key = (
        "estimated_basel_iii_transitional_tier1_common_capital_with_2014_phase_ins"
    )
    result = _fetch_metric(year, metric_key)
    if result is None:
        raise ValueError(
            f"Estimated Basel III transitional Tier 1 Common Capital not found for year {year}."
        )
    return result
