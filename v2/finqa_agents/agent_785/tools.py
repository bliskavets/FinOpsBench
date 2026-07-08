import os
import sqlite3
from typing import List

# ---------------------------------------------------------------------------
# tools.py  (NON-augmented version)
# ---------------------------------------------------------------------------
# This file exposes a minimal set of utility functions ("tools") that an agent
# can call to reason about cumulative shareholder return for any company that
# lives inside the synthetic_finance.db SQLite database.
#
# Each function is deliberately narrow in scope so that answering the target
# question ("what was the cumulative change in value for apple inc . between
# 2008 and 2013?") requires the agent to compose multiple tool calls.
# ---------------------------------------------------------------------------

_DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_connection():
    """Internal helper that returns a read-only connection to the database."""
    # `uri=True` allows us to open the DB read-only which is a good default for tools.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_fiscal_years_for_company(company: str) -> List[int]:
    """Return a sorted list of fiscal years for which we have data for the given company."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fiscal_year FROM shareholder_return
            WHERE lower(company) = lower(?)
            ORDER BY fiscal_year ASC;
            """,
            (company,),
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_value_for_company_year(company: str, fiscal_year: int) -> int:
    """Return the cumulative total shareholder return value for `company` in `fiscal_year`."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value FROM shareholder_return
            WHERE lower(company) = lower(?) AND fiscal_year = ?;
            """,
            (company, fiscal_year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No value found for company '{company}' in fiscal year {fiscal_year}."
        )
    return row[0]


# A slightly higher-level helper that could be handy for agents.

def get_first_and_last_year_for_company(company: str):
    """Return a tuple (first_year, last_year) for which the company has data."""
    years = list_fiscal_years_for_company(company)
    if not years:
        raise ValueError(f"Company '{company}' not found in database.")
    return years[0], years[-1]


# ---------------------------------------------------------------------------
# __all__ declaration so that `from tools import *` only exports the public API
# ---------------------------------------------------------------------------

__all__ = [
    "list_fiscal_years_for_company",
    "get_value_for_company_year",
    "get_first_and_last_year_for_company",
]
