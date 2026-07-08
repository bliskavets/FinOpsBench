import sqlite3
from typing import List, Tuple

"""
A richer toolset that sits on top of the **augmented** SQLite schema produced by
`synthetic_db_generator_augmented.py` (companies → obligations → amounts).
The public helpers intentionally expose information in *small, task-oriented* chunks
so that an agent has to chain several calls in order to arrive at the final answer.
"""

_DB_PATH = "synthetic_finance.db"  # must stay in-sync with the generator script

# ---------------------------------------------------------------------------
# ♻️  Internal helpers (NOT visible to the agent)
# ---------------------------------------------------------------------------

def _run_query(sql: str, params: Tuple = ()) -> List[Tuple]:
    """Execute a SQL query and return *all* rows as a list of tuples."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _run_query_single(sql: str, params: Tuple = ()) -> Tuple:
    rows = _run_query(sql, params)
    if not rows:
        raise ValueError(f"Query returned no data. SQL={sql!r} params={params!r}")
    return rows[0]


def _normalise(txt: str) -> str:
    return txt.lower().strip()

# ---------------------------------------------------------------------------
# 🛠️  Public tool functions
# ---------------------------------------------------------------------------


def list_companies() -> List[str]:
    """Return the names of **all** companies stored in the database."""
    sql = "SELECT name FROM companies ORDER BY name"
    return [row[0] for row in _run_query(sql)]


def search_company_by_keyword(keyword: str) -> List[str]:
    """Return company names that *case-insensitively* contain the supplied keyword."""
    like_pattern = f"%{_normalise(keyword)}%"
    sql = """
        SELECT name FROM companies
        WHERE LOWER(name) LIKE ?
        ORDER BY name
    """
    return [row[0] for row in _run_query(sql, (like_pattern,))]


def list_obligations_for_company(company_name: str) -> List[str]:
    """Return all obligation descriptions recorded for the given company."""
    sql = """
        SELECT o.name
        FROM obligations o
        JOIN companies c ON c.id = o.company_id
        WHERE LOWER(c.name) = ?
        ORDER BY o.name
    """
    return [row[0] for row in _run_query(sql, (_normalise(company_name),))]


def get_obligation_total_for_company(company_name: str, obligation_name: str) -> int:
    """
    Return the *total* contractual amount (in thousands of USD) for the specified
    obligation of the specified company.  This value corresponds to the row in
    `amounts` where the period label is exactly "total".
    """
    sql = """
        SELECT a.amount
        FROM amounts a
        JOIN obligations o   ON o.id = a.obligation_id
        JOIN companies  c    ON c.id = o.company_id
        WHERE LOWER(c.name) = ?
          AND LOWER(o.name) = ?
          AND a.period = 'total'
        LIMIT 1
    """
    row = _run_query_single(sql, (_normalise(company_name), _normalise(obligation_name)))
    return int(row[0])


def get_total_contractual_payments_for_company(company_name: str) -> int:
    """
    Return the *grand total* of contractual payment obligations for the company
    (i.e. the row whose obligation name starts with "total ").
    """
    sql = """
        SELECT a.amount
        FROM amounts a
        JOIN obligations o   ON o.id = a.obligation_id
        JOIN companies  c    ON c.id = o.company_id
        WHERE LOWER(c.name) = ?
          AND o.name LIKE 'total (%'
          AND a.period = 'total'
        LIMIT 1
    """
    row = _run_query_single(sql, (_normalise(company_name),))
    return int(row[0])

# ---------------------------------------------------------------------------
# 🎁  Additional (distractor) helpers – might tempt the agent but are not
#     necessary to solve the target question.
# ---------------------------------------------------------------------------


def get_random_company_obligation_totals(n: int = 3) -> List[Tuple[str, str, int]]:
    """Return *n* random (company, obligation, total) tuples drawn from the DB."""
    sql = """
        SELECT c.name, o.name, a.amount
        FROM amounts a
        JOIN obligations o ON o.id = a.obligation_id
        JOIN companies  c ON c.id = o.company_id
        WHERE a.period = 'total'
        ORDER BY RANDOM()
        LIMIT ?
    """
    return _run_query(sql, (n,))


def get_amount_by_period(company_name: str, obligation_name: str, period_label: str) -> int:
    """
    Return the dollar amount (in thousands) for a *specific* time period of an
    obligation.  Period labels are those in the disclosure, e.g. "less than 1 year",
    "3–5 years", "thereafter".
    """
    sql = """
        SELECT a.amount
        FROM amounts a
        JOIN obligations o ON o.id = a.obligation_id
        JOIN companies  c ON c.id = o.company_id
        WHERE LOWER(c.name) = ?
          AND LOWER(o.name) = ?
          AND LOWER(a.period) = ?
        LIMIT 1
    """
    row = _run_query_single(sql, (_normalise(company_name), _normalise(obligation_name), _normalise(period_label)))
    return int(row[0])