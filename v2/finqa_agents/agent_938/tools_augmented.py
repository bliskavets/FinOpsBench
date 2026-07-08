import sqlite3
from functools import lru_cache
from typing import List, Optional, Dict

"""
Augmented toolset tailored to the *augmented* synthetic database produced
by `synthetic_db_generator_augmented.py`.

The schema now contains normalised dimension tables:

    companies(id, company_name)
    cost_categories(id, category_name)
    fiscal_years(id, year)
    currencies(id, code, description)
    capitalized_costs(
        company_id, category_id, fiscal_year_id, currency_id, amount
    )

The helper-functions below purposefully expose only *logical* operations (what
an analyst would ask) instead of raw SQL.  This forces any downstream agent to
chain several tool calls to arrive at the final answer.
"""

DB_PATH = "synthetic_finance.db"  # default location set by the generator


# --------------------------- CONNECTION LAYER --------------------------- #
@lru_cache(maxsize=1)
def _get_conn() -> sqlite3.Connection:
    """Return a cached sqlite3 connection to the augmented database."""
    return sqlite3.connect(DB_PATH)


# ------------------------------ DIMENSIONS ----------------------------- #

def list_all_companies() -> List[str]:
    """Return the full list of company names in alphabetical order."""
    cur = _get_conn().cursor()
    cur.execute("SELECT company_name FROM companies ORDER BY company_name")
    return [row[0] for row in cur.fetchall()]


def get_company_id(company_name: str) -> Optional[int]:
    """Map a *company_name* to its internal surrogate key (or None)."""
    cur = _get_conn().cursor()
    cur.execute("SELECT id FROM companies WHERE company_name = ?", (company_name,))
    row = cur.fetchone()
    return None if row is None else row[0]


# ---------------------------------------------------------------------- #

def list_cost_categories() -> List[str]:
    """Return the list of all cost category names."""
    cur = _get_conn().cursor()
    cur.execute("SELECT category_name FROM cost_categories ORDER BY category_name")
    return [row[0] for row in cur.fetchall()]


def get_category_id(category_name: str) -> Optional[int]:
    cur = _get_conn().cursor()
    cur.execute("SELECT id FROM cost_categories WHERE category_name = ?", (category_name,))
    row = cur.fetchone()
    return None if row is None else row[0]


def list_categories_for_company(company_id: int) -> List[str]:
    """Return the unique set of category names for which *company_id* has data."""
    cur = _get_conn().cursor()
    cur.execute(
        """
        SELECT DISTINCT cc.category_name
        FROM cost_categories cc
        JOIN capitalized_costs c   ON c.category_id = cc.id
        WHERE c.company_id = ?
        ORDER BY cc.category_name
        """,
        (company_id,),
    )
    return [row[0] for row in cur.fetchall()]


# ---------------------------------------------------------------------- #

def list_fiscal_years() -> List[int]:
    cur = _get_conn().cursor()
    cur.execute("SELECT year FROM fiscal_years ORDER BY year")
    return [row[0] for row in cur.fetchall()]


def get_fiscal_year_id(year: int) -> Optional[int]:
    cur = _get_conn().cursor()
    cur.execute("SELECT id FROM fiscal_years WHERE year = ?", (year,))
    row = cur.fetchone()
    return None if row is None else row[0]


# ---------------------------------------------------------------------- #

def list_currencies() -> List[str]:
    """Return available ISO currency *codes* (e.g., 'USD', 'CAD')."""
    cur = _get_conn().cursor()
    cur.execute("SELECT code FROM currencies ORDER BY code")
    return [row[0] for row in cur.fetchall()]


def get_currency_id(code: str) -> Optional[int]:
    cur = _get_conn().cursor()
    cur.execute("SELECT id FROM currencies WHERE code = ?", (code,))
    row = cur.fetchone()
    return None if row is None else row[0]


# ------------------------------ FACT TOOL ------------------------------ #

def get_capitalized_cost(
    company_id: int,
    category_id: int,
    fiscal_year_id: int,
    currency_code: str = "USD",
) -> Optional[int]:
    """Return the *amount* in whole currency units for the given composite key.

    The helper first resolves *currency_code* -> currency_id internally.
    If no matching record exists it returns None.
    """
    curr_id = get_currency_id(currency_code)
    if curr_id is None:
        return None

    cur = _get_conn().cursor()
    cur.execute(
        """
        SELECT amount
        FROM capitalized_costs
        WHERE company_id = ?
          AND category_id = ?
          AND fiscal_year_id = ?
          AND currency_id = ?
        """,
        (company_id, category_id, fiscal_year_id, curr_id),
    )
    row = cur.fetchone()
    return None if row is None else row[0]


# --------------------------- DISTRACTOR TOOLS -------------------------- #

def get_total_costs_for_company_year(company_id: int, fiscal_year_id: int, currency_code: str = "USD") -> Optional[int]:
    """Return *sum* of all categories for a company in a fiscal year (may mislead)."""
    curr_id = get_currency_id(currency_code)
    if curr_id is None:
        return None
    cur = _get_conn().cursor()
    cur.execute(
        """
        SELECT SUM(amount)
        FROM capitalized_costs
        WHERE company_id = ? AND fiscal_year_id = ? AND currency_id = ?
        """,
        (company_id, fiscal_year_id, curr_id),
    )
    row = cur.fetchone()
    return None if row is None else (row[0] or 0)


def retrieve_random_commentary() -> str:
    """Return a generic financial footnote (informational, irrelevant)."""
    return (
        "Management believes that period-over-period fluctuations may occur "
        "due to market dynamics and currency translation effects. Past "
        "performance is not necessarily indicative of future results."
    )
