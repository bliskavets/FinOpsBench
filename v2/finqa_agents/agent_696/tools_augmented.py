import sqlite3
from datetime import datetime
from typing import List, Tuple, Optional

"""
Tools for the *augmented* synthetic finance environment.
Each tool is an isolated, human-readable function that exposes a very small
slice of the underlying SQLite database.  Agents must combine several tools
in sequence to uncover the final answer.

NOTE:  All numeric money values are stored in **millions of U.S. dollars**.
"""

DB_PATH = "synthetic_finance.db"  # single data source for every tool

# ---------------------------------------------------------------------------
# Internal helper utilities (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple) -> Optional[Tuple]:
    """Run a parametrised SELECT expected to return at most one row."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
#                 FINANCIAL DATA ACCESS TOOLS (multi-hop path)
# ---------------------------------------------------------------------------

def get_company_id(company_name: str) -> int:
    """Return the internal numeric ID for a company given its official name."""
    row = _fetch_one(
        "SELECT company_id FROM companies WHERE name = ?", (company_name,)
    )
    if row is None:
        raise ValueError(f"Company not found: {company_name}")
    return int(row[0])


def get_metric_id(metric_name: str) -> int:
    """Return the internal numeric ID for a metric (e.g. 'net_revenue')."""
    row = _fetch_one(
        "SELECT metric_id FROM metrics WHERE name = ?", (metric_name,)
    )
    if row is None:
        raise ValueError(f"Metric not found: {metric_name}")
    return int(row[0])


def get_financial_fact(company_id: int, year: int, metric_id: int) -> float:
    """Fetch the stored value for (company, year, metric).

    Parameters
    ----------
    company_id : int
        Numeric ID previously obtained via `get_company_id`.
    year : int
        Four-digit calendar year.
    metric_id : int
        Numeric metric ID previously obtained via `get_metric_id`.
    """
    row = _fetch_one(
        """
        SELECT value FROM financial_facts
        WHERE company_id = ? AND year = ? AND metric_id = ?
        """,
        (company_id, year, metric_id),
    )
    if row is None:
        raise ValueError("No financial fact found for the specified keys")
    return float(row[0])


def subtract_numbers(minuend: float, subtrahend: float) -> float:
    """Return `minuend - subtrahend` as a convenience math tool."""
    return minuend - subtrahend


def round_to_decimals(value: float, decimals: int) -> float:
    """Round *value* to the given number of decimal places and return it."""
    return round(value, decimals)

# ---------------------------------------------------------------------------
#                   EXPLORATION / DISTRACTOR TOOLS
# ---------------------------------------------------------------------------

def list_available_companies() -> List[str]:
    """Return an alphabetically-sorted list of all company names present."""
    rows = _fetch_all("SELECT name FROM companies ORDER BY name ASC")
    return [r[0] for r in rows]


def list_metrics_for_company(company_id: int) -> List[str]:
    """Return distinct metric names stored for a particular company ID."""
    rows = _fetch_all(
        """
        SELECT DISTINCT m.name
        FROM financial_facts f
        JOIN metrics m ON f.metric_id = m.metric_id
        WHERE f.company_id = ?
        ORDER BY m.name
        """,
        (company_id,),
    )
    return [r[0] for r in rows]

# ---- highly irrelevant utilities (noise) ----------------------------------

def get_average_temperature(station_name: str, start_date: str, end_date: str) -> float:
    """Return mean temperature (°C) for a weather station between two ISO dates.
    Totally unrelated to the financial question but tempting.
    """
    try:
        datetime.fromisoformat(start_date)
        datetime.fromisoformat(end_date)
    except ValueError:
        raise ValueError("Dates must be in ISO format YYYY-MM-DD")

    row = _fetch_one(
        """
        SELECT AVG(temp_c) FROM weather_observations wo
        JOIN weather w ON wo.station_id = w.station_id
        WHERE w.station_name = ? AND wo.date BETWEEN ? AND ?
        """,
        (station_name, start_date, end_date),
    )
    if row is None or row[0] is None:
        raise ValueError("No temperature data for given parameters")
    return float(row[0])


def get_fuel_price(fuel_name: str, date: str) -> float:
    """Return the price of a fuel on a specific date (USD / unit).
    Another red-herring tool not needed for our task.
    """
    try:
        datetime.fromisoformat(date)
    except ValueError:
        raise ValueError("Date must be in ISO format YYYY-MM-DD")

    row = _fetch_one(
        """
        SELECT price_per_unit FROM fuel_price_history fph
        JOIN fuel_prices fp ON fp.fuel_id = fph.fuel_id
        WHERE fp.fuel_name = ? AND fph.date = ?
        """,
        (fuel_name, date),
    )
    if row is None:
        raise ValueError("Price not available for given fuel and date")
    return float(row[0])