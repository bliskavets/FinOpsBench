"""
Augmented toolset for the *complex* synthetic finance environment created by
`synthetic_db_generator_augmented.py`.

Unlike the minimal toolset, data are now dispersed over multiple tables and
cover several companies and fiscal years.  The helper functions below expose a
STRICTLY READ-ONLY, high-level interface.  No SQL access is given directly – an
agent must reason which combination of calls will yield the information that is
relevant for the question.

High-level overview of the available helper functions ("tools"):

1. list_companies() -> List[str]
     Return every company name whose data exist in the database.

2. list_fiscal_years(company: str) -> List[int]
     Return all fiscal years for which *any* contractual-obligation data are
     present for the given company.  Case-insensitive match on the company
     name.  Returns an empty list when the company is unknown.

3. list_timeframes() -> List[str]
     Return the canonical timeframe codes (e.g. "total", "less_than_1_year", …)
     that can be queried via the other tools.

4. list_available_categories(company: str, fiscal_year: int) -> List[str]
     Return distinct obligation categories that exist for the selected
     (company, fiscal_year) pair.  This allows an agent to discover that there
     is a special aggregate category such as "total contractual obligations".

5. get_amount(company: str, fiscal_year: int, category: str, timeframe: str)
     -> Optional[float]
     Return the *amount* for the provided 4-tuple.  The look-up is
     case-insensitive for textual parameters.  If the combination does not
     exist in the database, `None` is returned.

6. get_average_amount_across_years(company: str, category: str, timeframe: str)
     -> Optional[float]
     A DEC0Y / distraction tool: it computes the simple arithmetic mean of the
     amounts for the given company **across all fiscal years**.  This function
     is NOT necessary to answer the target question but might look tempting.

All tools open the database in *read-only* mode.  The file path is resolved via
`SYNTHETIC_DB_PATH` environment variable (default: "synthetic_finance.db").
"""
from __future__ import annotations

import os
import sqlite3
from typing import List, Optional

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_db_path() -> str:
    return os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _get_connection():
    """Open the SQLite DB in read-only mode (URI syntax)."""
    uri = f"file:{_get_db_path()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return a sorted list of all company names contained in the DB."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM company_dim ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def list_fiscal_years(company: str) -> List[int]:
    """Return distinct fiscal years for which data exist for the given company."""
    sql = (
        """
        SELECT DISTINCT fy.fiscal_year
          FROM contractual_amount_fact f
          JOIN company_dim      c  ON c.company_id = f.company_id
          JOIN fiscal_year_dim  fy ON fy.fy_id     = f.fy_id
         WHERE lower(c.name) = lower(?)
         ORDER BY fy.fiscal_year;
        """
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(sql, (company,))
        return [row[0] for row in cur.fetchall()]


def list_timeframes() -> List[str]:
    """Return all canonical timeframe codes (snake_case)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT code FROM timeframe_dim ORDER BY tf_id;")
        return [row[0] for row in cur.fetchall()]


def list_available_categories(company: str, fiscal_year: int) -> List[str]:
    """List all obligation categories present for (company, fiscal_year)."""
    sql = (
        """
        SELECT DISTINCT cat.category
          FROM contractual_amount_fact f
          JOIN company_dim     c   ON c.company_id  = f.company_id
          JOIN fiscal_year_dim fy  ON fy.fy_id      = f.fy_id
          JOIN category_dim    cat ON cat.cat_id    = f.cat_id
         WHERE lower(c.name) = lower(?)
           AND fy.fiscal_year = ?
         ORDER BY cat.category;
        """
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(sql, (company, fiscal_year))
        return [row[0] for row in cur.fetchall()]


def get_amount(
    company: str,
    fiscal_year: int,
    category: str,
    timeframe: str,
) -> Optional[float]:
    """Return the amount for the specified (company, fiscal_year, category, timeframe).

    Parameters
    ----------
    company : str
        Company name (case-insensitive).
    fiscal_year : int
        Four-digit fiscal year, e.g. 2002.
    category : str
        Obligation category (exact text as listed by `list_available_categories`).
    timeframe : str
        One of the codes returned by `list_timeframes` (snake_case).

    Returns
    -------
    float or None
        The stored amount or `None` when the combination is not present.
    """
    sql = (
        """
        SELECT f.amount
          FROM contractual_amount_fact f
          JOIN company_dim      c   ON c.company_id = f.company_id
          JOIN fiscal_year_dim  fy  ON fy.fy_id     = f.fy_id
          JOIN category_dim     cat ON cat.cat_id   = f.cat_id
          JOIN timeframe_dim    tf  ON tf.tf_id     = f.tf_id
         WHERE lower(c.name)      = lower(?)
           AND fy.fiscal_year      = ?
           AND lower(cat.category) = lower(?)
           AND lower(tf.code)      = lower(?)
        """
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(sql, (company, fiscal_year, category, timeframe))
        row = cur.fetchone()
        return None if row is None else row[0]


# ---------------------------------------------------------------------------
# DEC0Y / distraction helper
# ---------------------------------------------------------------------------

def get_average_amount_across_years(
    company: str,
    category: str,
    timeframe: str,
) -> Optional[float]:
    """Return the *average* amount for (company, category, timeframe) across *all* fiscal years.

    This helper is **NOT** necessary for the target task; it merely adds noise
    so that an autonomous agent has to think about whether it really needs an
    average or a single-year figure.
    """
    sql = (
        """
        SELECT AVG(f.amount)
          FROM contractual_amount_fact f
          JOIN company_dim   c  ON c.company_id = f.company_id
          JOIN category_dim  cat ON cat.cat_id  = f.cat_id
          JOIN timeframe_dim tf  ON tf.tf_id    = f.tf_id
         WHERE lower(c.name)      = lower(?)
           AND lower(cat.category)= lower(?)
           AND lower(tf.code)     = lower(?);
        """
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(sql, (company, category, timeframe))
        row = cur.fetchone()
        return None if row is None else row[0]
