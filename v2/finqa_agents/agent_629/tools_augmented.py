import sqlite3
from functools import lru_cache
from typing import Dict, List, Optional, Union

DB_PATH = "synthetic_finance.db"  # Path used by the database-generation script.


# ---------------------------------------------------------------------------
# 🔌  Private helpers (not intended to be called by an agent)               
# ---------------------------------------------------------------------------

@lru_cache(maxsize=1)
def _get_connection() -> sqlite3.Connection:
    """Return a *cached* SQLite connection so multiple tool calls share it."""
    return sqlite3.connect(DB_PATH)


def _fetch_one(query: str, params: tuple) -> Optional[Union[int, float, str]]:
    cur = _get_connection().cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    return row[0] if row else None


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    cur = _get_connection().cursor()
    cur.execute(query, params)
    return cur.fetchall()


# ---------------------------------------------------------------------------
# 🛠️  Public tools – these are exposed to the agent                         
# ---------------------------------------------------------------------------

def list_available_companies() -> List[str]:
    """Return **all** company / index names known to the database."""
    rows = _fetch_all("SELECT company_name FROM companies ORDER BY company_name ASC")
    return [r[0] for r in rows]


def list_available_metrics() -> List[str]:
    """Return every financial metric that can be queried via this API."""
    rows = _fetch_all("SELECT metric_name FROM metrics ORDER BY metric_name ASC")
    return [r[0] for r in rows]


def get_company_first_year(company: str, metric: str = "CUMULATIVE_VALUE") -> Optional[int]:
    """Return the earliest fiscal year for which *metric* data exists for *company*."""
    query = (
        """
        SELECT MIN(r.fiscal_year)                           
        FROM   returns r                                    
               JOIN companies c ON r.company_id = c.company_id
               JOIN metrics  m ON r.metric_id  = m.metric_id
        WHERE  c.company_name = ? AND m.metric_name = ?
        """
    )
    return _fetch_one(query, (company, metric))


def get_company_metric_years(company: str, metric: str = "CUMULATIVE_VALUE") -> List[int]:
    """Return **all** fiscal years for which we have *metric* data for *company*."""
    rows = _fetch_all(
        """
        SELECT DISTINCT r.fiscal_year
        FROM   returns r                                    
               JOIN companies c ON r.company_id = c.company_id
               JOIN metrics  m ON r.metric_id  = m.metric_id
        WHERE  c.company_name = ? AND m.metric_name = ?
        ORDER BY r.fiscal_year
        """,
        (company, metric),
    )
    return [r[0] for r in rows]


def get_company_metric_value(company: str, year: int, metric: str = "CUMULATIVE_VALUE") -> Optional[float]:
    """Return *metric* value for *company* in *year* (or *None* if absent)."""
    query = (
        """
        SELECT r.value
        FROM   returns r                                    
               JOIN companies c ON r.company_id = c.company_id
               JOIN metrics  m ON r.metric_id  = m.metric_id
        WHERE  c.company_name = ? AND m.metric_name = ? AND r.fiscal_year = ?
        """
    )
    return _fetch_one(query, (company, metric, year))


def calculate_percentage_return(start_value: float, end_value: float) -> str:
    """Compute percentage return between *start_value* → *end_value*, rounded."""
    if start_value == 0:
        raise ValueError("Start value cannot be zero.")
    pct = (end_value - start_value) / start_value * 100.0
    return f"{round(pct)}%"

# ---------------------------------------------------------------------------
# 🎲  Some intentionally *irrelevant* / *misleading* tools                  
# ---------------------------------------------------------------------------

def get_dividend_yield(company: str, year: int) -> Optional[float]:
    """Retrieve the DIVIDEND_YIELD metric — not required for the main task."""
    return get_company_metric_value(company, year, metric="DIVIDEND_YIELD")


def get_holiday_name(date_yyyy_mm_dd: str) -> Optional[str]:
    """Return the holiday name for a given date (completely unrelated noise)."""
    return _fetch_one("SELECT holiday_name FROM holiday_calendar WHERE holiday_dt = ?", (date_yyyy_mm_dd,))
