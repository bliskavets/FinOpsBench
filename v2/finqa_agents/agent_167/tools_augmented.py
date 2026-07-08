import sqlite3, os
from typing import List, Tuple, Optional

"""
tools_augmented.py
------------------
A richer set of abstractions on top of the augmented synthetic database produced by
`synthetic_db_generator_augmented.py`.  The tools are deliberately low-level and
composable so that an agent needs several hops to retrieve the pieces of
information required to answer the question about the impairment adjustment
ratio.

Every public function below is meant to be exposed as an individual *tool* to an
agentic runner.  Doc-strings therefore describe the exact observable behaviour.

The database file path is resolved from the environment variable
`SYNTHETIC_FINANCE_DB` (default: ./synthetic_finance.db).
"""

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

###############################################################################
# Internal helpers (NOT exposed as tools)
###############################################################################

def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a SELECT and return all rows as list of tuples."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows


def _fetch_one(query: str, params: Tuple) -> Optional[Tuple]:
    """Return the first row or None."""
    rows = _fetch_all(query, params)
    return rows[0] if rows else None

###############################################################################
# Public tools
###############################################################################

def list_companies() -> List[str]:
    """Return a list with the names of all companies present in the database."""
    rows = _fetch_all("SELECT name FROM companies ORDER BY name;")
    return [r[0] for r in rows]


def search_companies(keyword: str) -> List[str]:
    """Fuzzy search helper. Return company names that contain *keyword* (case-insensitive)."""
    pattern = f"%{keyword.lower()}%"
    rows = _fetch_all(
        "SELECT name FROM companies WHERE lower(name) LIKE ? ORDER BY name;",
        (pattern,),
    )
    return [r[0] for r in rows]


def get_company_id(company_name: str) -> int:
    """Translate a *company_name* into its internal numeric company_id."""
    row = _fetch_one("SELECT company_id FROM companies WHERE name = ?;", (company_name,))
    if row is None:
        raise ValueError(f"Company '{company_name}' not found.")
    return row[0]


def list_metric_codes() -> List[Tuple[str, str]]:
    """Return all available (metric_code, metric_name) tuples in alphabetical order of name."""
    rows = _fetch_all("SELECT metric_code, name FROM metrics ORDER BY name;")
    return [(r[0], r[1]) for r in rows]


def get_metric_code_by_name(metric_name: str) -> str:
    """Return the metric_code that exactly matches *metric_name* (case-sensitive)."""
    row = _fetch_one("SELECT metric_code FROM metrics WHERE name = ?;", (metric_name,))
    if row is None:
        raise ValueError(f"Metric '{metric_name}' not found.")
    return row[0]


def list_years_for_company(company_id: int) -> List[int]:
    """Give back the years for which the specified company has financial reports (ascending)."""
    rows = _fetch_all(
        "SELECT DISTINCT year FROM financial_reports WHERE company_id = ? ORDER BY year;",
        (company_id,),
    )
    return [r[0] for r in rows]


def get_report_id(company_id: int, year: int) -> int:
    """Return the report_id for *company_id* in a particular *year* (report_type is ignored)."""
    row = _fetch_one(
        "SELECT report_id FROM financial_reports WHERE company_id = ? AND year = ?;",
        (company_id, year),
    )
    if row is None:
        raise ValueError(f"No report for company_id={company_id} in year={year}.")
    return row[0]


def get_metric_value(report_id: int, metric_code: str) -> float:
    """Return the *absolute_value* stored for a given metric in a specific report."""
    row = _fetch_one(
        "SELECT absolute_value FROM metric_values WHERE report_id = ? AND metric_code = ?;",
        (report_id, metric_code),
    )
    if row is None:
        raise ValueError(f"Metric '{metric_code}' not found for report_id={report_id}.")
    return row[0]

# A purposely misleading tool that returns *raw_value* including currency symbols & punctuation.
# Agents who rely on this value will have to parse it, which is error-prone — it acts as a trap.

def get_raw_metric_string(report_id: int, metric_code: str) -> str:
    """Return the textual *raw_value* as stored in filings (e.g. "$ -9,379 ( 9,379 )")."""
    row = _fetch_one(
        "SELECT raw_value FROM metric_values WHERE report_id = ? AND metric_code = ?;",
        (report_id, metric_code),
    )
    if row is None:
        raise ValueError(
            f"Raw metric string for code '{metric_code}' not found in report_id={report_id}."
        )
    return row[0]

# Another distraction: returns the *unit* (e.g., "USD_thousands"). Not useful for the ratio.

def get_metric_unit(metric_code: str) -> str:
    """Return the canonical measurement unit associated with *metric_code*."""
    row = _fetch_one("SELECT unit FROM metric_values WHERE metric_code = ? LIMIT 1;", (metric_code,))
    if row is None:
        raise ValueError(f"Unit for metric_code '{metric_code}' not found.")
    return row[0]
