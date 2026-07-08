import sqlite3
from typing import Dict, List, Tuple, Optional

"""
Augmented toolset that operates on the richer, normalised database
built by `synthetic_db_generator_augmented.py`.
Every public function below is intended to be exposed to an LLM agent as
an individual tool.  Each carries a descriptive doc-string so that an
agent can understand its purpose without knowing the underlying schema.
"""

DB_PATH = "synthetic_finance.db"  # default path used by the DB generator


# ---------------------------------------------------------------------------
# Helper – internal use only
# ---------------------------------------------------------------------------

def _run_query(sql: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only query against the SQLite database and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_expense_categories() -> List[Dict[str, str]]:
    """
    Return a list of all expense categories that exist in the system.

    Each element of the list is a dictionary with keys:
        • "code"        – short category code (e.g., "OFD").
        • "description" – human-readable description.

    Example
    -------
    >>> list_expense_categories()
    [
        {"code": "COMP", "description": "Compensation and related costs"},
        {"code": "ADMIN", "description": "Administrative fees"},
        {"code": "OFD", "description": "Occupancy and facility costs with depreciation"},
        ...
    ]
    """
    rows = _run_query(
        """SELECT code, description FROM expense_categories ORDER BY code;"""
    )
    return [{"code": code, "description": desc} for code, desc in rows]


def get_category_code_by_keyword(keyword: str) -> Optional[str]:
    """
    Look up the *code* of the first expense category whose description
    contains the provided keyword (case-insensitive).

    Parameters
    ----------
    keyword : str
        Keyword (or phrase) to search for inside the description.

    Returns
    -------
    str | None
        The matching category code, or *None* if no match is found.
    """
    rows = _run_query(
        """
        SELECT code
        FROM expense_categories
        WHERE LOWER(description) LIKE '%' || LOWER(?) || '%'
        LIMIT 1;
        """,
        (keyword,),
    )
    return rows[0][0] if rows else None


def get_expense_change_dollar(category_code: str, fiscal_year: int) -> Dict[str, float]:
    """
    Retrieve the *dollar* change for a specific expense category and year.

    Parameters
    ----------
    category_code : str
        Short code identifying the expense category (e.g., "OFD").
    fiscal_year : int
        The **current** fiscal year whose change *vs. prior year* is requested.

    Returns
    -------
    Dict[str, float]
        A dictionary with two keys:
            • "change_id"  : internal identifier that can be passed to
                               `get_expense_change_percent`.
            • "change_mn"  : dollar change in millions.

    Raises
    ------
    ValueError if the combination is not found.
    """
    rows = _run_query(
        """
        SELECT d.id, d.change_mn
        FROM expense_change_dollar AS d
        JOIN expense_categories  AS c ON c.id = d.category_id
        WHERE c.code = ? AND d.fiscal_year = ?;
        """,
        (category_code, fiscal_year),
    )
    if not rows:
        raise ValueError(
            f"No dollar change data found for category '{category_code}' in year {fiscal_year}."
        )
    change_id, change_mn = rows[0]
    return {"change_id": float(change_id), "change_mn": float(change_mn)}


def get_expense_change_percent(change_id: int) -> float:
    """
    Given a *change_id* (obtained from `get_expense_change_dollar`),
    return the corresponding percent change.

    Parameters
    ----------
    change_id : int
        Identifier of the change record.

    Returns
    -------
    float
        Percent change relative to the prior year.

    Raises
    ------
    ValueError if the `change_id` is not present.
    """
    rows = _run_query(
        """
        SELECT change_pct
        FROM expense_change_percent
        WHERE change_id = ?;
        """,
        (change_id,),
    )
    if not rows:
        raise ValueError(f"No percent change found for change_id {change_id}.")
    (pct,) = rows[0]
    return float(pct)


def calculate_prior_year_amount(change_mn: float, change_pct: float) -> float:
    """
    Utility to compute the *prior year's* amount when the dollar and
    percent change versus that prior year are known.

    Formula
    -------
        prior_year_amount = change_mn / (change_pct / 100)
    """
    if change_pct == 0:
        raise ZeroDivisionError("Percentage change cannot be zero.")
    return change_mn / (change_pct / 100.0)


def get_yearly_expense_amount(category_code: str, fiscal_year: int) -> float:
    """
    Return the recorded amount (in millions) for the specified category
    and fiscal year.  This can be useful for cross-checking or for
    computing the *current* year amount from the prior-year figure and
    the computed change, but is *not* strictly necessary to obtain the
    answer to our target question.
    """
    rows = _run_query(
        """
        SELECT y.amount_mn
        FROM yearly_expense_amounts AS y
        JOIN expense_categories     AS c ON c.id = y.category_id
        WHERE c.code = ? AND y.fiscal_year = ?;
        """,
        (category_code, fiscal_year),
    )
    if not rows:
        raise ValueError(
            f"No yearly amount found for category '{category_code}' in year {fiscal_year}."
        )
    return float(rows[0][0])
