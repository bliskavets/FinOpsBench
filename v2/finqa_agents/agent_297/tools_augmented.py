import sqlite3
from typing import List, Tuple, Optional, Dict

"""
This module exposes a richer collection of tools that operate on the **augmented**
synthetic_finance.db produced by `synthetic_db_generator_augmented.py`.
The database schema is intentionally more complex (companies / categories /
records) so that an agent must perform several reasoning hops to arrive at the
same answer as in the minimal environment.

Guiding principles for tool design in this augmented setting:

1.  Provide *primitive* tools that expose only small, well-scoped chunks of
    information (e.g. mapping a company name to its surrogate key).
2.  Provide *analytical* helpers that build on the primitives but still require
    multiple calls to reach the final solution.
3.  Add several utility / distraction helpers that are **not** necessary for
    the correct solution yet appear plausible, in order to increase the search
    space for an LLM agent.
"""

DB_PATH_DEFAULT = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Primitive reference-table look-ups
# ---------------------------------------------------------------------------

def list_companies(db_path: str = DB_PATH_DEFAULT) -> List[str]:
    """Return the list of all company names present in the database."""
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM companies ORDER BY name")
        return [row[0] for row in cur.fetchall()]


def get_company_id(company_name: str, db_path: str = DB_PATH_DEFAULT) -> Optional[int]:
    """Translate a *company_name* to its surrogate ID (or None if not found)."""
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM companies WHERE name = ?", (company_name,))
        row = cur.fetchone()
        return row[0] if row else None


def list_debt_categories(db_path: str = DB_PATH_DEFAULT) -> List[str]:
    """Return a list of all debt-category descriptions."""
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT description FROM debt_categories ORDER BY description")
        return [row[0] for row in cur.fetchall()]


def get_category_id(category_description: str, db_path: str = DB_PATH_DEFAULT) -> Optional[int]:
    """Translate a category *description* to its surrogate ID (or None)."""
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM debt_categories WHERE description = ?", (category_description,))
        row = cur.fetchone()
        return row[0] if row else None

# ---------------------------------------------------------------------------
# Record-level accessors
# ---------------------------------------------------------------------------

def get_debt_records(company_id: int,
                     category_id: int,
                     start_year: Optional[int] = None,
                     end_year: Optional[int] = None,
                     db_path: str = DB_PATH_DEFAULT) -> List[Tuple[int, int]]:
    """Return (year, amount_thousands) tuples for the supplied *company_id* &
    *category_id* between *start_year* and *end_year* (inclusive).  When the
    start/end bounds are omitted, all years are returned."""

    sql = [
        "SELECT fiscal_year, amount_thousands",
        "FROM debt_records",
        "WHERE company_id = ? AND category_id = ?",
    ]
    params: List = [company_id, category_id]

    if start_year is not None:
        sql.append("AND fiscal_year >= ?")
        params.append(start_year)
    if end_year is not None:
        sql.append("AND fiscal_year <= ?")
        params.append(end_year)

    sql.append("ORDER BY fiscal_year")

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("\n".join(sql), params)
        return [(row[0], row[1]) for row in cur.fetchall()]


def get_debt_amount(company_id: int, category_id: int, fiscal_year: int,
                    db_path: str = DB_PATH_DEFAULT) -> Optional[int]:
    """Return the debt amount_thousands for a single (company, category, year)
    triple.  If multiple records exist, the **largest** amount is returned under
    the assumption that duplicates represent repeated disclosures.  Returns
    None if no match is found."""
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT MAX(amount_thousands)
            FROM debt_records
            WHERE company_id = ? AND category_id = ? AND fiscal_year = ?
            """,
            (company_id, category_id, fiscal_year),
        )
        row = cur.fetchone()
        return row[0] if row and row[0] is not None else None

# ---------------------------------------------------------------------------
# Higher-level analytical helpers
# ---------------------------------------------------------------------------

def get_top_n_debt_for_company_category(company_name: str,
                                        category_description: str,
                                        n: int = 2,
                                        db_path: str = DB_PATH_DEFAULT) -> List[Tuple[int, int]]:
    """Return the *n* years with the highest debt amounts for the specified
    (company, category).  Each element is (year, amount_thousands), sorted from
    largest amount downward.  Empty list if no data found."""
    comp_id = get_company_id(company_name, db_path)
    cat_id = get_category_id(category_description, db_path)
    if comp_id is None or cat_id is None:
        return []

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fiscal_year, amount_thousands
            FROM debt_records
            WHERE company_id = ? AND category_id = ?
            GROUP BY fiscal_year
            ORDER BY amount_thousands DESC
            LIMIT ?
            """,
            (comp_id, cat_id, n),
        )
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Numeric utilities (pure Python – no DB access)
# ---------------------------------------------------------------------------

def calculate_percent_higher(bigger: int, smaller: int, round_result: bool = True) -> float:
    """Compute how many percent *bigger* exceeds *smaller*.
    Behaviour identical to the counterpart in the minimal environment."""
    if smaller == 0:
        raise ValueError("The 'smaller' argument must be non-zero.")
    pct = (bigger - smaller) / smaller * 100.0
    return round(pct) if round_result else pct


def format_percent(value: float) -> str:
    """Format a numeric percentage, stripping any *x.0* artefacts and appending
    the percent sign."""
    if value == int(value):
        return f"{int(value)}%"
    return f"{value}%"

# ---------------------------------------------------------------------------
# Distraction / non-essential helpers  (These are *not* required for the
# canonical solution but may look tempting to an agent.)
# ---------------------------------------------------------------------------

def get_average_debt_for_company(company_name: str, category_description: str = None,
                                 db_path: str = DB_PATH_DEFAULT) -> Optional[float]:
    """Return the average debt amount (in thousands) for *company_name*.
    When *category_description* is provided, the calculation is limited to that
    category; otherwise it spans *all* categories.  Returns None if no data."""
    comp_id = get_company_id(company_name, db_path)
    if comp_id is None:
        return None

    sql = [
        "SELECT AVG(amount_thousands) FROM debt_records WHERE company_id = ?",
    ]
    params: List = [comp_id]
    if category_description is not None:
        cat_id = get_category_id(category_description, db_path)
        if cat_id is None:
            return None
        sql.append("AND category_id = ?")
        params.append(cat_id)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(" ".join(sql), params)
        row = cur.fetchone()
        return row[0] if row and row[0] is not None else None


def get_total_debt_by_year(company_name: str, fiscal_year: int,
                           db_path: str = DB_PATH_DEFAULT) -> Optional[int]:
    """Return the *sum* of debt across all categories for *company_name* in the
    specified *fiscal_year*.  Provided mainly as additional noise."""
    comp_id = get_company_id(company_name, db_path)
    if comp_id is None:
        return None

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(amount_thousands)
            FROM debt_records
            WHERE company_id = ? AND fiscal_year = ?
            """,
            (comp_id, fiscal_year),
        )
        row = cur.fetchone()
        return row[0] if row and row[0] is not None else None

# A fun, completely irrelevant helper – an obvious trap.
_fun_quotes = [
    "The stock market is a device for transferring money from the impatient to the patient. — Warren Buffett",
    "An investment in knowledge pays the best interest. — Benjamin Franklin",
    "Know what you own, and know why you own it. — Peter Lynch",
]

def get_random_financial_quote() -> str:
    """Return a random inspirational investment quote (useless for answering the question)."""
    import random
    return random.choice(_fun_quotes)
