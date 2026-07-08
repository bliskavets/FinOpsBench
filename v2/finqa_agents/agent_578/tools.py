import os
import sqlite3
from typing import Union

# Default path where the synthetic database is stored.  The evaluator
# can override this at runtime by setting the FINANCE_DB_PATH env-var.
DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")

###############################################################################
# Helper (internal) – obtain a connection.  NOT exposed to the agent.
###############################################################################

def _get_connection():
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' does not exist – have you run the "
            "synthetic_db_generator?"
        )
    return sqlite3.connect(DB_PATH)

###############################################################################
# Public tools that an agent can invoke.
###############################################################################

def get_principal_payment_due(year: Union[int, str]) -> int:
    """Return the principal repayment amount (in thousands) scheduled for the
    supplied calendar year.

    Parameters
    ----------
    year : int | str
        The year to query (e.g. 2006, 2007).  The value can be provided as an
        integer or as a string.  If the year is not found in the schedule an
        informative exception is raised.

    Returns
    -------
    int
        The repayment amount expressed in thousands of dollars.
    """
    year_str = str(year)
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT amount FROM principal_repayments WHERE year = ?""", (year_str,)
        )
        row = cur.fetchone()

    if row is None:
        raise ValueError(f"No repayment record found for year {year_str}.")
    return int(row[0])


def calculate_change(amount_earlier: int, amount_later: int) -> int:
    """Compute the change between two repayment amounts (earlier – later).

    The function simply performs the arithmetic *amount_earlier minus
    amount_later* and returns the difference.  This exists as a separate tool
    so that an agent has to perform at least two tool calls – one to fetch the
    raw amounts and another to compute the change – thereby enforcing a multi-
    hop reasoning trajectory.
    """
    return amount_earlier - amount_later


# A simple registry so external orchestration (e.g. smol-agents) can discover
# available tools dynamically.
ALL_TOOLS = [
    get_principal_payment_due,
    calculate_change,
]