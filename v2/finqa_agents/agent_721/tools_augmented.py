"""tools_augmented.py

An extended set of helper tools that sit on top of the augmented synthetic
finance database produced by `synthetic_db_generator_augmented.py`.

Each tool is intentionally small and single-purpose so that an agent needs to
chain several calls together in order to answer questions such as the ROI on
an investment in Applied Materials between two years.

NOTE:  Direct SQL access is *not* exposed.  All interaction with the underlying
SQLite file happens through the narrow abstractions defined below.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
#                         INTERNAL DB CONNECTION HELPERS
# ---------------------------------------------------------------------------

_DB_PATH = Path("synthetic_finance.db")


def _get_conn() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the synthetic DB."""
    return sqlite3.connect(f"file:{_DB_PATH.as_posix()}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
#                                   TOOL 1
# ---------------------------------------------------------------------------


def list_companies_by_sector(sector: str) -> List[str]:
    """Return all company names that belong to a given sector.

    This creates some distraction because many questions only need one
    particular company, but the agent first has to discover/recall its name.
    """
    query = """
        SELECT name
        FROM companies
        WHERE sector = ?
        ORDER BY name
    """
    with _get_conn() as conn:
        rows = conn.execute(query, (sector,)).fetchall()
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
#                                   TOOL 2
# ---------------------------------------------------------------------------


def list_report_dates(company_name: str, metric_type: str = "cumulative_total_return") -> List[str]:
    """Return the set of report dates that have *metric_type* for *company*.

    The dates are ISO formatted strings (YYYY-MM-DD) sorted in ascending order.
    """
    query = """
        SELECT r.report_date
        FROM companies       AS c
        JOIN reports         AS r ON r.company_id = c.id
        JOIN metrics         AS m ON m.report_id  = r.id
        WHERE c.name = ?
          AND m.metric_type = ?
        ORDER BY r.report_date
    """
    with _get_conn() as conn:
        rows = conn.execute(query, (company_name, metric_type)).fetchall()
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
#                                   TOOL 3
# ---------------------------------------------------------------------------


def get_metric_value(company_name: str, report_date: str, metric_type: str) -> Optional[float]:
    """Return the *value* of *metric_type* for *company* on *report_date*.

    If no such (company, date, metric) tuple exists, return `None`.
    """
    query = """
        SELECT m.value
        FROM companies AS c
        JOIN reports   AS r ON r.company_id = c.id
        JOIN metrics   AS m ON m.report_id  = r.id
        WHERE c.name       = ?
          AND r.report_date = ?
          AND m.metric_type = ?
    """
    with _get_conn() as conn:
        row = conn.execute(query, (company_name, report_date, metric_type)).fetchone()
    return row[0] if row else None


# ---------------------------------------------------------------------------
#                                   TOOL 4
# ---------------------------------------------------------------------------


def get_first_report_date_in_year(company_name: str, year: int, metric_type: str = "cumulative_total_return") -> Optional[str]:
    """Return the earliest report date in *year* that contains *metric_type*.

    This is especially helpful when the question references an *annual* point
    in time whereas the DB stores precise ISO dates.
    """
    year_prefix = f"{year:04d}-"
    query = """
        SELECT r.report_date
        FROM companies AS c
        JOIN reports   AS r ON r.company_id = c.id
        JOIN metrics   AS m ON m.report_id  = r.id
        WHERE c.name       = ?
          AND m.metric_type = ?
          AND r.report_date LIKE ?
        ORDER BY r.report_date
        LIMIT 1
    """
    with _get_conn() as conn:
        row = conn.execute(query, (company_name, metric_type, f"{year_prefix}%")).fetchone()
    return row[0] if row else None


# ---------------------------------------------------------------------------
#                                   TOOL 5 (red herring)
# ---------------------------------------------------------------------------


def get_quarterly_dividends(company_name: str, start_year: int, end_year: int) -> List[float]:
    """Return a list with all dividend per-share amounts between the two years.

    This tool is *irrelevant* for the ROI question but is provided to make the
    environment noisier and to tempt an agent down an unnecessary path.
    """
    query = """
        SELECT d.dividend_per_share
        FROM companies  AS c
        JOIN dividends  AS d ON d.company_id = c.id
        WHERE c.name = ?
          AND d.ex_date BETWEEN ? AND ?
        ORDER BY d.ex_date
    """
    with _get_conn() as conn:
        rows = conn.execute(query, (company_name, f"{start_year}-01-01", f"{end_year}-12-31")).fetchall()
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
#                                   PUBLIC API
# ---------------------------------------------------------------------------

__all__ = [
    "list_companies_by_sector",
    "list_report_dates",
    "get_metric_value",
    "get_first_report_date_in_year",
    "get_quarterly_dividends",
]
