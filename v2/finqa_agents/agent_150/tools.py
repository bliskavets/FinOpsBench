import os
import sqlite3
from typing import Optional

# Path to the synthetic database.  In all test runs the DB will be generated
# before the tools are imported.  We keep the name constant so the agent does
# not have to guess it.
_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

#######################################################################
#                           TOOL 1                                    #
#######################################################################

def get_money_pool_balance(year: int) -> Optional[int]:
    """
    Return Entergy Arkansas's money-pool receivable (positive) or payable
    (negative) balance, stated in thousands of dollars, for the given year-end.

    Parameters
    ----------
    year : int
        The fiscal year-end (e.g. 2016 represents the balance at
        31-Dec-2016).

    Returns
    -------
    int | None
        The balance in thousands, or None if the year is not present in the
        database.
    """
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(f"Synthetic DB not found at {_DB_PATH}. Run the generator first.")

    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT balance_thousands FROM money_pool_balances WHERE year = ?;",
        (year,)
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]

#######################################################################
#                           TOOL 2                                    #
#######################################################################

def cash_flow_effect_from_balance_change(old_balance_thousands: int, new_balance_thousands: int) -> int:
    """
    Given two successive year-end money-pool balances, compute the cash-flow
    impact (in thousands) of the change between them, following standard
    working-capital logic used in the reconciliation of net income to cash
    from operating activities.

    Logic
    -----
    • Change in account = New balance − Old balance
    • For receivables/payables: Cash-flow impact = −(Change in account)

    Therefore a decrease in a payable (or an increase in a receivable) is a
    USE of cash (negative sign).  An increase in a payable (or decrease in a
    receivable) is a SOURCE of cash (positive sign).

    Parameters
    ----------
    old_balance_thousands : int
        Prior-year balance.
    new_balance_thousands : int
        Current-year balance.

    Returns
    -------
    int
        Cash-flow effect in thousands (negative = use of cash, positive =
        source of cash).
    """
    change = new_balance_thousands - old_balance_thousands
    return -change