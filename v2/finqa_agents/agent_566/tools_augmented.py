import sqlite3
from functools import lru_cache
from datetime import datetime
from typing import List, Tuple, Optional

"""
A richer set of high-level tools that operate on the augmented synthetic
finance database created by ``synthetic_db_generator_augmented.py``.

Only *abstract* accessors that expose specific, business-level pieces of
information are provided – there is **no raw SQL access**.  Several helper
functions (e.g. for fuel contracts) are intentionally included even though
they are *not* required for the target task.  They serve as potential
"rabbit holes" for an autonomous agent, thereby increasing the complexity of
the environment.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (cached connection, normalisation utilities)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=1)
def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def _normalise(text: str) -> str:
    return text.strip().lower()

# ---------------------------------------------------------------------------
# PAYMENT-RELATED TOOLS (relevant to the ground-truth path)
# ---------------------------------------------------------------------------

def list_payment_categories() -> List[Tuple[str, str]]:
    """Return the list of all payment category *codes* along with their human
    readable *descriptions*, sorted alphabetically by code.
    """
    cur = _get_conn().execute(
        "SELECT category_code, description FROM payment_categories ORDER BY category_code"
    )
    return [(row[0], row[1]) for row in cur.fetchall()]


def get_category_code(description_substring: str) -> Optional[str]:
    """Find the unique *category_code* whose description contains the supplied
    *substring* (case-insensitive).

    Returns ``None`` if no match is found.
    """
    like_expr = f"%{description_substring.lower()}%"
    cur = _get_conn().execute(
        """
        SELECT category_code
        FROM payment_categories
        WHERE LOWER(description) LIKE ?
        """,
        (like_expr,),
    )
    row = cur.fetchone()
    return None if row is None else row[0]


def get_company_payments(
    company_name: str,
    category_code: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> List[Tuple[str, float]]:
    """Return a list of (effective_date ISO-string, amount_million) matching the
    supplied filters.

    Parameters
    ----------
    company_name : str
        Target operating company.  Case is ignored.
    category_code : str
        The payment *category_code* to filter on (exact match).
    start_date, end_date : str, optional
        Inclusive date range filter in ``YYYY-MM-DD`` format.  If *None*, the
        bound is left open.
    """
    company_norm = _normalise(company_name)
    cur = _get_conn().execute(
        """
        SELECT p.effective_date, p.amount_million
        FROM payments AS p
        JOIN companies AS c ON c.company_id = p.company_id
        WHERE LOWER(c.company_name) = ? AND p.category_code = ?
        AND (? IS NULL OR p.effective_date >= ?)
        AND (? IS NULL OR p.effective_date <= ?)
        ORDER BY p.effective_date
        """,
        (
            company_norm,
            category_code,
            start_date,
            start_date,
            end_date,
            end_date,
        ),
    )
    return [(row[0], float(row[1])) for row in cur.fetchall()]

# ---------------------------------------------------------------------------
# ORGANISATIONAL EXPLORATION TOOLS (helpful but not strictly required)
# ---------------------------------------------------------------------------

def list_operating_companies() -> List[str]:
    """Return the names of all companies present in the database (sorted).
    """
    cur = _get_conn().execute("SELECT company_name FROM companies ORDER BY company_name")
    return [row[0] for row in cur.fetchall()]


def get_company_region(company_name: str) -> Optional[str]:
    """Return the two-letter region code for *company_name* (or ``None`` if not found)."""
    cur = _get_conn().execute(
        "SELECT region FROM companies WHERE LOWER(company_name) = ?",
        (_normalise(company_name),),
    )
    row = cur.fetchone()
    return None if row is None else row[0]

# ---------------------------------------------------------------------------
# DISTRACTOR / NOISE TOOLS (not needed for the correct answer)
# ---------------------------------------------------------------------------

def list_fuel_contracts(company_name: str) -> List[dict]:
    """Return a list of dictionaries describing fuel contracts for *company_name*.
    Intended to act as a potential distraction for an autonomous agent.
    """
    cur = _get_conn().execute(
        """
        SELECT start_date, end_date, supplier, volume_kt, price_per_t
        FROM fuel_contracts as f
        JOIN companies as c ON c.company_id = f.company_id
        WHERE LOWER(c.company_name) = ?
        ORDER BY start_date
        """,
        (_normalise(company_name),),
    )
    out = []
    for row in cur.fetchall():
        out.append(
            {
                "start_date": row[0],
                "end_date": row[1],
                "supplier": row[2],
                "volume_kt": row[3],
                "price_per_t": row[4],
            }
        )
    return out


def get_latest_payment(company_name: str, category_code: str) -> Optional[Tuple[str, float]]:
    """Return the *most recent* (effective_date, amount) tuple matching the filters.
    Added mainly as a potential trap: for our ground-truth path the *latest*
    intra-system payment is *not* what we need.  If no payment exists, ``None``
    is returned.
    """
    payments = get_company_payments(company_name, category_code)
    return None if not payments else payments[-1]  # already ordered by date
