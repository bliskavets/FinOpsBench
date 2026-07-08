import sqlite3
from typing import List, Tuple

"""
Augmented Toolset for the synthetic finance environment
======================================================
These Python callables are the ONLY interface an agent is allowed to use to
query the underlying SQLite database (``synthetic_finance.db``).  Direct SQL
access is **not** exposed.

The design goal is two-fold:
    1. Give the agent everything it needs – but **nothing more direct** – to
       compute the long-term-debt payments for the three-year horizon that
       begins after Entergy’s 2016 statement date.
    2. Increase task difficulty by also offering several tempting yet
       irrelevant helper functions.

All monetary figures are already expressed in **thousands of US dollars**.
"""

_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NO doc-strings → they will not be shown to the agent)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple) -> Tuple:
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public-facing tools – these will be visible to an LLM agent
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return the alphabetically-sorted company names that exist in the
    database."""
    rows = _fetch_all("SELECT name FROM Companies ORDER BY name ASC;")
    return [r[0] for r in rows]


def get_statement_date(company_name: str) -> str:
    """Return the most recent financial-statement date (ISO-8601 string) that
    belongs to the specified company.  If none exists, an empty string is
    returned."""
    row = _fetch_one(
        """
        SELECT statement_date
        FROM StatementMeta sm
        JOIN Companies c ON c.id = sm.company_id
        WHERE c.name = ?
        ORDER BY statement_date DESC
        LIMIT 1;""",
        (company_name,),
    )
    return row[0] if row else ""


def list_payment_categories() -> List[str]:
    """Return every distinct payment category present in the database."""
    rows = _fetch_all("SELECT category_name FROM PaymentCategories ORDER BY category_name ASC;")
    return [r[0] for r in rows]


def list_years_for_payments(company_name: str, category_name: str) -> List[int]:
    """Return the list of calendar years for which the given *company* has at
    least one payment record in the requested *category* (sorted ascending)."""
    rows = _fetch_all(
        """
        SELECT DISTINCT p.year
        FROM Payments p
        JOIN Companies c       ON c.id  = p.company_id
        JOIN PaymentCategories pc ON pc.id = p.category_id
        WHERE c.name = ? AND pc.category_name = ?
        ORDER BY p.year ASC;""",
        (company_name, category_name),
    )
    return [int(r[0]) for r in rows]


def get_payment_amount(company_name: str, category_name: str, year: int) -> int:
    """Return the *amount_k* value (thousands) for a specific *company*,
    *category* and *year*.  If the combination is missing, 0 is returned."""
    row = _fetch_one(
        """
        SELECT amount_k
        FROM Payments p
        JOIN Companies c       ON c.id  = p.company_id
        JOIN PaymentCategories pc ON pc.id = p.category_id
        WHERE c.name = ? AND pc.category_name = ? AND p.year = ?;""",
        (company_name, category_name, year),
    )
    return int(row[0]) if row else 0


def sum_numbers(numbers: List[int]) -> int:
    """Utility helper that returns the arithmetic sum of *numbers*.  Provided
    so that an agent can aggregate several yearly figures."""
    return sum(numbers)

# ---------------------------------------------------------------------------
# Distractor / decoy tools (increase surface area – optional to use)
# ---------------------------------------------------------------------------

def random_payment(company_name: str) -> Tuple[int, int]:
    """Return a random (year, amount) pair from *any* payment category for the
    chosen company.  TOTALLY IRRELEVANT for the long-term-debt question, yet
    it might lure unsophisticated agents into dead-ends."""
    row = _fetch_one(
        """
        SELECT year, amount_k
        FROM Payments p
        JOIN Companies c ON c.id = p.company_id
        WHERE c.name = ?
        ORDER BY RANDOM()
        LIMIT 1;""",
        (company_name,),
    )
    return (int(row[0]), int(row[1])) if row else (0, 0)


def list_years_for_category_across_companies(category_name: str) -> List[int]:
    """Return all distinct years that appear for *any* company within the given
    *category*.  This wide-scope view is **not necessary** to solve the task
    but may entice the agent to over-collect information."""
    rows = _fetch_all(
        """
        SELECT DISTINCT year
        FROM Payments p
        JOIN PaymentCategories pc ON pc.id = p.category_id
        WHERE pc.category_name = ?
        ORDER BY year ASC;""",
        (category_name,),
    )
    return [int(r[0]) for r in rows]
