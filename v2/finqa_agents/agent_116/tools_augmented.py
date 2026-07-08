import sqlite3
from typing import List, Tuple, Optional

# Path to the SQLite database produced by `synthetic_db_generator_augmented.py`.
_DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers (not tools)                                                #
###############################################################################

def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only query and return all rows."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


def _fetch_one(query: str, params: Tuple = ()) -> Optional[Tuple]:
    """Run a query and return the first row (or None)."""
    rows = _fetch_all(query, params)
    return rows[0] if rows else None


def _lookup_metric_id(metric_code: str) -> int:
    row = _fetch_one("SELECT id FROM metrics WHERE code = ?", (metric_code,))
    if row is None:
        raise ValueError(f"Metric code '{metric_code}' not found in database")
    return int(row[0])

###############################################################################
# Publicly exposed tool functions                                             #
###############################################################################


def list_all_entities() -> List[str]:
    """
    Return the names of all entities that have at least one valuation record
    for the *total_return_value* metric.  This prevents purely decorative
    entities with no numeric data from appearing in the list.
    """
    metric_id = _lookup_metric_id("total_return_value")
    rows = _fetch_all(
        """
        SELECT DISTINCT e.name
        FROM entities e
        JOIN valuations v ON v.entity_id = e.id
        WHERE v.metric_id = ?
        """,
        (metric_id,),
    )
    return [r[0] for r in rows]


def get_total_return_value(entity_name: str, valuation_date: str) -> float:
    """
    Fetch the *total return value* (numeric) for a given entity on a specific
    valuation date (ISO YYYY-MM-DD).  Raises if the record cannot be found.

    Example:
        >>> get_total_return_value("hum", "2014-12-31")
        140.0
    """
    metric_id = _lookup_metric_id("total_return_value")
    row = _fetch_one(
        """
        SELECT v.value
        FROM valuations v
        JOIN entities  e ON e.id  = v.entity_id
        JOIN calendar_dates d ON d.id = v.date_id
        WHERE e.name = ? AND d.cal_date = ? AND v.metric_id = ?
        """,
        (entity_name, valuation_date, metric_id),
    )
    if row is None:
        raise ValueError(f"No total return value for {entity_name} on {valuation_date}")
    return float(row[0])


def calculate_percentage_change(initial_value: float, later_value: float) -> float:
    """Compute percentage change from `initial_value` to `later_value`."""
    if initial_value == 0:
        raise ValueError("Initial value cannot be zero when computing percentage change")
    return ((later_value / initial_value) - 1.0) * 100.0


def list_calendar_dates_between(start_date: str, end_date: str) -> List[str]:
    """
    Utility that returns all stored calendar dates (ISO format) that fall
    between `start_date` and `end_date` inclusive.  This is mostly noise for
    the agent but might help if it wants to iterate through dates.
    """
    rows = _fetch_all(
        "SELECT cal_date FROM calendar_dates WHERE cal_date BETWEEN ? AND ? ORDER BY cal_date",
        (start_date, end_date),
    )
    return [r[0] for r in rows]


def get_economic_indicator_value(indicator: str, date: str) -> float:
    """
    Retrieve a macro-economic indicator value for the supplied date.  This tool
    exists purely as a distraction; the returned numbers are synthetic and not
    relevant to the investment-return question.
    """
    row = _fetch_one(
        "SELECT value FROM economic_indicators WHERE indicator = ? AND date = ?",
        (indicator, date),
    )
    if row is None:
        raise ValueError(f"Indicator {indicator} not found for {date}")
    return float(row[0])