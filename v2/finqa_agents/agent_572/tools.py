import sqlite3
from typing import Tuple

DB_PATH = "synthetic_finance.db"  # default path used by the generators

# ---------------------------------------------------------------------------
# Low-level internal helper (NOT exposed as a tool) --------------------------
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple):
    """Internal helper to run a query against the SQLite DB and return one row."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data found for query: %s" % query)
    return row

# ---------------------------------------------------------------------------
# Public tools ---------------------------------------------------------------
# ---------------------------------------------------------------------------

def get_metric_value(year: int, metric: str) -> Tuple[float, str]:
    """Return the numeric value and its unit for a specific financial metric in a given year.

    Example usage:
        >>> value, unit = get_metric_value(2008, "investment_advisory_revenue")
        # value -> 1.76 , unit -> "billion"
    """
    value, unit = _fetch_one(
        "SELECT value, unit FROM financial_metrics WHERE year=? AND metric=?;",
        (year, metric),
    )
    return float(value), unit


def get_yearly_delta(from_year: int, to_year: int, metric: str) -> Tuple[float, str]:
    """Return the absolute delta (to_year minus from_year) for a given metric.

    The sign reflects the direction: negative means the metric decreased in
    the later year; positive means it increased.
    """
    delta_value, unit = _fetch_one(
        """
        SELECT delta_value, unit
        FROM yearly_metric_deltas
        WHERE from_year=? AND to_year=? AND metric=?;
        """,
        (from_year, to_year, metric),
    )
    return float(delta_value), unit


def convert_billions_to_millions(amount_in_billions: float) -> float:
    """Utility tool: convert a dollar figure expressed in *billions* to *millions*."""
    return amount_in_billions * 1_000


def convert_value(value: float, from_unit: str, to_unit: str) -> float:
    """General purpose unit converter between 'billion' and 'million'.

    Currently supports only these two units because they are sufficient for
    the present synthetic environment.
    """
    unit_map = {
        ("billion", "million"): 1_000,
        ("million", "billion"): 1 / 1_000,
    }
    key = (from_unit.lower(), to_unit.lower())
    if key not in unit_map:
        raise ValueError(f"Conversion from {from_unit} to {to_unit} not supported.")
    return value * unit_map[key]
