"""tools.py

High-level helper functions that hide the raw SQL layer from the agent.  
Each function represents a **single, well-defined** piece of information
an analyst might need when reasoning about the company’s operating-lease
profile.

Only the abstractions that are strictly required to compute the target
percentage change are exposed.  The agent will have to compose several of
them (multi-hop reasoning) to obtain the final answer:

1. fetch_historical_rental_expense            – step 1: get FY-2019 base.
2. fetch_future_operating_lease_commitment    – step 2: get FY-2020 lease cash-out.
3. convert_thousands_to_millions              – step 3: normalise the 2020 figure.

The database file is expected to be located at the default path
"synthetic_finance.db" (created by *synthetic_db_generator.py*).
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Union

# ---------------------------------------------------------------------------
# Internal utility
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")


def _open_conn():
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"The expected sqlite database '{_DB_PATH}' does not exist. "
            "Run synthetic_db_generator.py first."
        )
    return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def fetch_historical_rental_expense(fiscal_year: int) -> float:
    """Return the company’s total rental expense for *fiscal_year* in **millions** USD.

    Example
    -------
    >>> fetch_historical_rental_expense(2019)
    92.3
    """
    with _open_conn() as conn:
        cur = conn.execute(
            "SELECT expense_millions FROM rental_expenses WHERE fiscal_year = ?", (fiscal_year,)
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No rental-expense data for fiscal year {fiscal_year}.")
    return float(row[0])


def fetch_future_operating_lease_commitment(fiscal_year: Union[int, str]) -> int:
    """Return the *disclosed* minimum operating-lease payment for `fiscal_year` in **thousands** USD.

    According to SEC filing conventions, the commitment schedule is
    presented in thousands.  Users who need an amount in millions can
    convert it with :func:`convert_thousands_to_millions`.

    Parameters
    ----------
    fiscal_year : int | str
        Either a year like ``2020`` or one of the textual buckets such as
        "later years".
    """
    # Accept both int and str for convenience.
    fy_key = str(fiscal_year)
    with _open_conn() as conn:
        cur = conn.execute(
            "SELECT operating_leases_thousands FROM future_minimum_payments WHERE fiscal_year = ?",
            (fy_key,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No future commitment row found for fiscal year '{fiscal_year}'.")
    return int(row[0])


def convert_thousands_to_millions(amount_thousands: Union[int, float]) -> float:
    """Utility that converts dollar amounts from *thousands* to *millions*.

    Example
    -------
    >>> convert_thousands_to_millions(79_789)
    79.789
    """
    return float(amount_thousands) / 1_000.0
