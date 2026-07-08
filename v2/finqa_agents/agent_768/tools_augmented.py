"""Augmented toolset exposing high-level finance helper functions.
All tools interact with the augmented SQLite database created by
`synthetic_db_generator_augmented.py`.  Direct SQL access is kept internal
so that an agent must rely on the abstractions provided here.

IMPORTANT:  All monetary amounts returned by these tools that deal with
EPS or Net Income are expressed in:
  – EPS:      U.S. dollars per share (float)
  – Net Income: millions of U.S. dollars (float)
  – Share counts: millions of shares (float)
"""

from typing import List, Optional, Union
import sqlite3

DB_PATH = "synthetic_finance.db"  # default location produced by the DB generator

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple) -> Optional[Union[int, float, str]]:
    """Execute a SELECT that should return a single scalar cell. Returns None
    if the query yields no rows.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Public tools – these are the functions exposed to an agent
# ---------------------------------------------------------------------------

def list_available_companies() -> List[str]:
    """Return the list of company names available in the database."""
    rows = _fetch_all("SELECT name FROM companies ORDER BY company_id;")
    return [r[0] for r in rows]


def get_company_id(company_name: str) -> int:
    """Translate a human-readable company name to the internal company_id.

    Args:
        company_name: Exact name as stored in the DB (case sensitive).
    Returns:
        Integer company_id.
    Raises:
        ValueError if the company name is unknown.
    """
    cid = _fetch_one("SELECT company_id FROM companies WHERE name = ?;", (company_name,))
    if cid is None:
        raise ValueError(f"Company not found: {company_name}")
    return int(cid)


def get_eps(company_id: int, fiscal_year: int, eps_type: str = "basic") -> float:
    """Retrieve earnings-per-share for the given company / year / type.

    Args:
        company_id: Integer company identifier (see `get_company_id`).
        fiscal_year: Four-digit fiscal year (e.g., 2007).
        eps_type: Either "basic" or "diluted" (defaults to "basic").
    Returns:
        EPS value in dollars per share (float).
    """
    if eps_type not in {"basic", "diluted"}:
        raise ValueError("eps_type must be 'basic' or 'diluted'")
    val = _fetch_one(
        """
        SELECT eps_value FROM eps
         WHERE company_id = ? AND fiscal_year = ? AND eps_type = ?;
        """,
        (company_id, fiscal_year, eps_type),
    )
    if val is None:
        raise ValueError(
            f"EPS not found for company_id={company_id}, year={fiscal_year}, type={eps_type}"
        )
    return float(val)


def get_share_count(company_id: int, fiscal_year: int, share_type: str = "basic") -> float:
    """Return weighted-average share count (in millions) for a given year.

    Args:
        company_id: Integer company identifier.
        fiscal_year: Four-digit fiscal year.
        share_type: "basic" or "diluted" (defaults to "basic").
    Returns:
        Share count in millions (float).
    """
    if share_type not in {"basic", "diluted"}:
        raise ValueError("share_type must be 'basic' or 'diluted'")
    val = _fetch_one(
        """
        SELECT share_count FROM share_counts
         WHERE company_id = ? AND fiscal_year = ? AND share_type = ?;
        """,
        (company_id, fiscal_year, share_type),
    )
    if val is None:
        raise ValueError(
            f"Share count not found for company_id={company_id}, year={fiscal_year}, type={share_type}"
        )
    return float(val)


def get_reported_financial_metric(company_id: int, fiscal_year: int, metric_name: str) -> Optional[float]:
    """Fetch a metric exactly as stored in the `financial_results` table.

    This can be useful to retrieve values like total revenue or *reported* net
    income.  Note that some (company, year, metric) combinations might not be
    present in the table – in such a case, the function returns None instead
    of raising.

    Args:
        company_id: Integer company identifier.
        fiscal_year: Four-digit fiscal year.
        metric_name: Name of the metric (e.g., "net_income", "total_revenue").
    Returns:
        The metric value (float) when available, otherwise None.
    """
    val = _fetch_one(
        """
        SELECT value FROM financial_results
         WHERE company_id = ? AND fiscal_year = ? AND metric_name = ?;
        """,
        (company_id, fiscal_year, metric_name),
    )
    return None if val is None else float(val)


def list_metrics_for_year(company_id: int, fiscal_year: int) -> List[str]:
    """Return all metric names recorded for a given company & year."""
    rows = _fetch_all(
        """
        SELECT metric_name FROM financial_results
         WHERE company_id = ? AND fiscal_year = ?
         ORDER BY metric_name;
        """,
        (company_id, fiscal_year),
    )
    return [r[0] for r in rows]


# A small utility that could tempt an agent but purposely fails for 2007

def get_reported_net_income(company_id: int, fiscal_year: int) -> Optional[float]:
    """Return *reported* net income if it exists in the DB.  For some years
    (including 2007) the value has not been recorded and the function will
    return None.
    """
    return get_reported_financial_metric(company_id, fiscal_year, "net_income")
