import sqlite3
from typing import List

# Path to the sqlite database produced by ``synthetic_db_generator.py``
DB_PATH = "synthetic_finance.db"

#######################################################################
# Helper – internal use only                                           #
#######################################################################

def _fetch_value_by_label(label: str) -> int:
    """Internal helper that fetches *amount_thousands* from the
    *lease_payment_schedule* table for the given *label*.
    The helper purposefully stays private so the agent cannot query
    arbitrary labels directly – only the curated public tools are
    exposed.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_thousands
        FROM lease_payment_schedule
        WHERE label = ?
        LIMIT 1;
        """,
        (label,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Label '{label}' not found in database.")
    return row[0]

#######################################################################
# Public tools – these are the ONLY functions the agent can call.      #
#######################################################################

def get_total_future_minimum_lease_payments() -> int:
    """Return the *total* future minimum lease payments for Entergy
    Louisiana (in thousands of dollars).

    This value can be combined with the output of
    *get_amount_representing_interest()* to determine what portion of
    the total will be used for interest payments.
    """
    return _fetch_value_by_label("total")


def get_amount_representing_interest() -> int:
    """Return the amount that represents *interest* embedded in the
    future minimum lease payments (in thousands of dollars)."""
    return _fetch_value_by_label("less : amount representing interest")


# A decoy / supplementary tool – not strictly required but useful for
# additional exploration paths.  It exposes the year-by-year schedule.

def list_all_annual_lease_payment_rows() -> List[dict]:
    """Return every row from the *lease_payment_schedule* table as a
    list of dictionaries having *label* and *amount_thousands* keys.

    While this data is more granular than needed for the immediate
    question, an agent may examine it to understand the structure of
    the schedule before zooming in on the totals.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """SELECT label, amount_thousands FROM lease_payment_schedule;"""
    )
    rows = [
        {"label": label, "amount_thousands": amount}
        for label, amount in cur.fetchall()
    ]
    conn.close()
    return rows
