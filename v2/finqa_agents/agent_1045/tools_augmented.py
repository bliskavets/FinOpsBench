import sqlite3
from typing import List, Tuple, Optional

"""
Tools for the augmented synthetic finance environment.
All helper functions hide the raw SQL and expose only semantically meaningful
operations that could plausibly be available to a financial‐analysis agent.

IMPORTANT:  Monetary fields whose names end with _mm are expressed in millions of
U.S. dollars, consistent with the scenario description.  Share counts returned
by these tools are NOT scaled unless explicitly stated.
"""

DB_PATH = "synthetic_finance.db"

############################
# Low-level helper (private)
############################

def _fetch_one(query: str, params: Tuple = ()) -> Optional[Tuple]:
    """Run a query and return a single row (or None)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a query and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

##########################################
# Public tools intended for the LLM agent
##########################################

# ---------- Stage 1:  Work with dividend forecasts ---------- #

def get_available_dividend_forecast_periods() -> List[str]:
    """Return a list of textual period descriptions for which a dividend forecast exists.

    Example return value: ["next twelve months", "fiscal 2018", "next twenty four months"]."""
    rows = _fetch_all(
        """
        SELECT DISTINCT period_description
          FROM dividend_forecast_periods
         ORDER BY period_description COLLATE NOCASE;
        """
    )
    return [r[0] for r in rows]


def get_forecast_id_by_description(period_description: str) -> int:
    """Return the internal ID for a dividend forecast period.

    Raises ValueError if the period cannot be found.
    """
    row = _fetch_one(
        """
        SELECT id
          FROM dividend_forecast_periods
         WHERE LOWER(period_description) = LOWER(?)
         LIMIT 1;
        """,
        (period_description,),
    )
    if row is None:
        raise ValueError(f"No forecast period matching '{period_description}' found")
    return int(row[0])


def get_metric_value_for_forecast(forecast_id: int, metric: str) -> float:
    """Return a numeric value (in millions USD) for the given metric within a forecast.

    Parameters
    ----------
    forecast_id : int
        ID obtained from get_forecast_id_by_description.
    metric : str
        The metric name, e.g. "total_dividends".
    """
    row = _fetch_one(
        """
        SELECT value_mm
          FROM dividend_forecast_values
         WHERE forecast_id = ?
           AND LOWER(metric) = LOWER(?)
         LIMIT 1;
        """,
        (forecast_id, metric),
    )
    if row is None:
        raise ValueError(f"Metric '{metric}' not found for forecast ID {forecast_id}")
    return float(row[0])


def get_announcement_id_from_forecast(forecast_id: int) -> int:
    """Return the dividend_announcement ID that underlies a specific forecast period."""
    row = _fetch_one(
        """
        SELECT based_on_announcement_id
          FROM dividend_forecast_periods
         WHERE id = ?
         LIMIT 1;
        """,
        (forecast_id,),
    )
    if row is None:
        raise ValueError(f"Forecast ID {forecast_id} does not exist")
    return int(row[0])

# ---------- Stage 2:  Work with dividend announcements ---------- #

def get_dividend_details(announcement_id: int) -> Tuple[str, float, str]:
    """Return (announcement_date, dividend_per_share, frequency) for a specific announcement ID."""
    row = _fetch_one(
        """
        SELECT announcement_date, dividend_per_share, frequency
          FROM dividend_announcements
         WHERE id = ?
         LIMIT 1;
        """,
        (announcement_id,),
    )
    if row is None:
        raise ValueError(f"Announcement ID {announcement_id} not found")
    ann_date, per_share, freq = row
    return ann_date, float(per_share), freq


def convert_periodic_to_annual(dividend_per_share: float, frequency: str) -> float:
    """Convert a per-period dividend into an annualised per-share amount.

    Accepted frequency values (case-insensitive): "quarterly", "semi-annual", "annual".
    """
    freq = frequency.lower().strip()
    if freq == "quarterly":
        factor = 4
    elif freq in {"semi-annual", "semiannual"}:
        factor = 2
    elif freq == "annual":
        factor = 1
    else:
        raise ValueError(f"Unsupported frequency '{frequency}'")
    return dividend_per_share * factor

# ---------- Distractor / supplementary tools ---------- #

def get_remaining_share_repurchase_authorization(as_of_date: str) -> float:
    """Return the remaining share-repurchase authorization (in millions USD) as of the specified ISO date.
    If multiple authorizations exist on or before the date, the most recent one is used.
    """
    row = _fetch_one(
        """
        SELECT remaining_authorization_mm
          FROM share_repurchase_authorizations
         WHERE authorization_date <= ?
         ORDER BY authorization_date DESC
         LIMIT 1;
        """,
        (as_of_date,),
    )
    if row is None:
        raise ValueError("No repurchase authorization data available for the given date")
    return float(row[0])

__all__ = [
    # Core forecast tools
    "get_available_dividend_forecast_periods",
    "get_forecast_id_by_description",
    "get_metric_value_for_forecast",
    "get_announcement_id_from_forecast",
    # Announcement tools
    "get_dividend_details",
    "convert_periodic_to_annual",
    # Distractor
    "get_remaining_share_repurchase_authorization",
]