import os
import sqlite3
from typing import Optional

# Default path for the synthetic database that the generator creates.
_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _get_db_connection():
    """Return a read-only SQLite connection to the synthetic finance DB."""
    # The `uri` flag with query parameter `mode=ro` opens the DB read-only. If the
    # file does not exist an exception will be raised – this helps surface errors.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


def _fetch_amount(category: str) -> Optional[int]:
    """Fetch the `amount_thousands` for a given category from the DB.

    Returns `None` when the category is not present.
    """
    with _get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_thousands
              FROM entergy_lease_payments
             WHERE LOWER(category) = LOWER(?)
            """,
            (category,),
        )
        row = cur.fetchone()
        return row[0] if row else None

# ---------------------------------------------------------------------------
# Public tools – these are intended to be callable by a reasoning agent.
# ---------------------------------------------------------------------------

def get_total_future_minimum_lease_payment():
    """Return the *total* future minimum lease payments for Entergy Louisiana.

    The value is returned as an **integer number of thousands of dollars**
    (e.g. 472429 represents 472,429,000 USD).
    """
    value = _fetch_amount("total")
    if value is None:
        raise ValueError("Total future minimum lease payment not found in DB.")
    return value


def get_interest_component_of_lease_payments():
    """Return the amount representing *interest* within the future lease payments.

    The value is returned as an **integer number of thousands of dollars**
    (e.g. 209895 represents 209,895,000 USD).
    """
    value = _fetch_amount("interest")
    if value is None:
        raise ValueError("Interest component not found in DB.")
    return value


def compute_percentage(part: float, whole: float, precision: int = 1) -> str:
    """Return `part / whole` expressed as a percentage string.

    Example:
        >>> compute_percentage(209895, 472429)
        '44.4%'
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage with a denominator of 0.")
    percent = (part / whole) * 100.0
    fmt = f"{{:.{precision}f}}%"
    return fmt.format(percent)


# A convenience alias that some agents might find useful – this is *not* the
# single-step solution as it requires two other tools to supply the values.

def percentage_of_interest_over_total(precision: int = 1) -> str:
    """Compute the percentage of interest within total lease payments.

    Internally this tool still calls the individual primitive tools, but for an
    agent this provides a slightly higher-level abstraction while maintaining a
    multi-hop provenance chain inside the implementation.
    """
    interest = get_interest_component_of_lease_payments()
    total = get_total_future_minimum_lease_payment()
    return compute_percentage(interest, total, precision)


# Exported symbol list for * explicit * tool discovery (some frameworks honour
# __all__ for reflection).
__all__ = [
    "get_total_future_minimum_lease_payment",
    "get_interest_component_of_lease_payments",
    "compute_percentage",
    "percentage_of_interest_over_total",
]