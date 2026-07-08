import sqlite3
from typing import Optional

# ---------------------------------------------------------------------------
# Tool abstractions over the synthetic_finance.db produced in step 2.
# ---------------------------------------------------------------------------
# IMPORTANT:  These tools purposely expose only *business* concepts.  They do
# not allow the agent to run free-form SQL.  Each helper is narrowly scoped so
# that a correct chain of calls is required to obtain the final answer.
# ---------------------------------------------------------------------------

_DB_PATH = "synthetic_finance.db"  # Default location used by generators


def _connect(db_path: Optional[str] = None):
    """Return a read-only sqlite3 connection to the synthetic database."""
    path = db_path or _DB_PATH
    # uri trick to make the connection read-only
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Primary tools relevant to operating-lease analysis
# ---------------------------------------------------------------------------

def get_operating_lease_payment(reporting_year: int, payment_year: str) -> float:
    """
    Return the future minimum operating-lease payment (in millions of USD)
    that is scheduled to come due in the specified *payment_year* according to
    the disclosure for *reporting_year*.

    Example:  get_operating_lease_payment(2016, "2017") -> 461.0
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
            FROM lease_payments
            WHERE reporting_year = ?
              AND payment_year   = ?
              AND lease_type     = 'operating'
            """,
            (reporting_year, payment_year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError("Requested operating-lease figure not found in database")
    return float(row[0])


def get_total_operating_lease_minimum_payments(reporting_year: int) -> float:
    """
    Return the *total* future minimum operating-lease payments (in millions of
    USD) disclosed for the given reporting_year.

    Example: get_total_operating_lease_minimum_payments(2016) -> 3043.0
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
            FROM lease_payments
            WHERE reporting_year = ?
              AND payment_year   = 'Total'
              AND lease_type     = 'operating'
            """,
            (reporting_year,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError("Total operating-lease payments not found in database")
    return float(row[0])


# ---------------------------------------------------------------------------
# Supplementary / potentially distracting tools (not required for the answer)
# ---------------------------------------------------------------------------

def get_capital_lease_payment(reporting_year: int, payment_year: str) -> float:
    """Return the capital-lease payment for the given years (in millions USD)."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
            FROM lease_payments
            WHERE reporting_year = ?
              AND payment_year   = ?
              AND lease_type     = 'capital'
            """,
            (reporting_year, payment_year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError("Requested capital-lease figure not found in database")
    return float(row[0])


def list_available_payment_buckets(reporting_year: int, lease_type: str = "operating"):
    """Return a list of payment buckets (e.g., '2017', '2018', 'Total', …)."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT payment_year
            FROM lease_payments
            WHERE reporting_year = ? AND lease_type = ?
            ORDER BY payment_year
            """,
            (reporting_year, lease_type),
        )
        buckets = [row[0] for row in cur.fetchall()]
    return buckets


__all__ = [
    "get_operating_lease_payment",
    "get_total_operating_lease_minimum_payments",
    "get_capital_lease_payment",
    "list_available_payment_buckets",
]