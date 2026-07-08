import sqlite3
from typing import List, Tuple

"""
A richer set of helper functions ("tools") that operate on the *augmented* synthetic
finance database (synthetic_finance.db).  The API is intentionally more granular
so that an agent has to chain several calls to reach the final answer.

Key ideas for multi-hop reasoning
--------------------------------
1.  The amount for a *parent* loan category might not be stored explicitly (or
    could be misleading if the agent is careless).  The safer path is:
       parent → list children → fetch each child amount → aggregate.
2.  Category identifiers are hidden; the agent must work **only** with names.
3.  Several distractor helpers expose tempting but irrelevant information.

The minimal correct path to solve the question
==============================================
1.  use `list_institutions()` and pick "The Goldman Sachs Group, Inc." (GS).
2.  call `list_child_categories('loans backed by commercial real estate')`
    which returns ['commercial real estate – US', 'commercial real estate – international'].
3.  for each of those children, call
        get_loan_amount('The Goldman Sachs Group, Inc.', <child>, 2016)
4.  sum the two numbers (helper `sum_amounts` can be used) –> 4,761.
5.  get the total loans receivable gross for 2016 via
        get_loan_amount('The Goldman Sachs Group, Inc.', 'total loans receivable gross', 2016)
    (this *is* stored explicitly and equals 50,181).
6.  feed part & whole into `compute_percentage()` and format the answer.
"""

DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers                                                            #
###############################################################################

def _fetch_one(sql: str, params: Tuple):
    """Return the first column of the first row for the given query."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data found for the supplied parameters")
    return row[0]


def _fetch_all(sql: str, params: Tuple) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# Public tools                                                                #
###############################################################################

def list_institutions() -> List[str]:
    """Return a sorted list of all institutions present in the database."""
    rows = _fetch_all("SELECT name FROM institutions ORDER BY name", ())
    return [r[0] for r in rows]


def list_child_categories(parent_category_name: str) -> List[str]:
    """Return the *direct* child categories of the provided parent category name."""
    sql = """
        SELECT c2.name
        FROM loan_categories AS c1
        JOIN loan_categories AS c2 ON c2.parent_id = c1.id
        WHERE LOWER(c1.name) = LOWER(?)
        ORDER BY c2.name
    """
    rows = _fetch_all(sql, (parent_category_name,))
    return [r[0] for r in rows]


def get_loan_amount(institution_name: str, category_name: str, year: int) -> float:
    """Return the amount (in $ millions) for a specific institution/category/year."""
    sql = """
        SELECT la.amount_mn
        FROM loan_amounts AS la
        JOIN institutions  AS i  ON i.id  = la.institution_id
        JOIN loan_categories AS c ON c.id = la.category_id
        JOIN fiscal_years AS fy  ON fy.id = la.year_id
        WHERE LOWER(i.name) = LOWER(?)
          AND LOWER(c.name) = LOWER(?)
          AND fy.year = ?
    """
    return float(_fetch_one(sql, (institution_name, category_name, year)))


def sum_amounts(institution_name: str, category_names: List[str], year: int) -> float:
    """Helper that loops over `get_loan_amount` and returns the aggregate total."""
    total = 0.0
    for cat in category_names:
        total += get_loan_amount(institution_name, cat, year)
    return total


def compute_percentage(part: float, whole: float, rounding: str = "round") -> float:
    """Return (part / whole) * 100.  Default rounding is to nearest whole number."""
    if whole == 0:
        raise ValueError("Cannot compute percentage – denominator is zero")
    pct = (part / whole) * 100.0
    return round(pct) if rounding == "round" else pct

###############################################################################
# Extra / distractor tools                                                    #
###############################################################################

def average_amount_across_institutions(category_name: str, year: int) -> float:
    """Return the mean amount for *all* institutions for the given category/year."""
    sql = """
        SELECT AVG(la.amount_mn)
        FROM loan_amounts AS la
        JOIN loan_categories AS c ON c.id = la.category_id
        JOIN fiscal_years AS fy ON fy.id = la.year_id
        WHERE LOWER(c.name) = LOWER(?) AND fy.year = ?
    """
    return float(_fetch_one(sql, (category_name, year)))


def total_for_category_over_years(institution_name: str, category_name: str) -> float:
    """Sum a category for all years (useful but **irrelevant** for the main task)."""
    sql = """
        SELECT SUM(la.amount_mn)
        FROM loan_amounts AS la
        JOIN institutions  AS i  ON i.id  = la.institution_id
        JOIN loan_categories AS c ON c.id = la.category_id
        WHERE LOWER(i.name) = LOWER(?) AND LOWER(c.name) = LOWER(?)
    """
    return float(_fetch_one(sql, (institution_name, category_name)))
