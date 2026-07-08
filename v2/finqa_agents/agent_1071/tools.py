import sqlite3
from typing import List, Optional

_DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py

###############################################################################
# Internal helpers                                                             #
###############################################################################

def _fetch_amount_by_label(label_keyword: str) -> Optional[float]:
    """Return the numeric amount (in millions) for the *first* record whose
    label contains the given keyword (case-insensitive).  If nothing matches
    the keyword, ``None`` is returned.
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_millions
        FROM   debts
        WHERE  LOWER(label) LIKE '%' || LOWER(?) || '%'
        LIMIT  1;
        """,
        (label_keyword,),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])

###############################################################################
# Public tool functions                                                        #
###############################################################################

def get_total_long_term_debt_2013_kmp() -> float:
    """Return *Total long-term debt 2013 KMP* (in millions).

    Financial analysts often need this figure as the base component before
    adding or subtracting re-classifications or current maturities.  The value
    is fetched from the synthetic database and returned as a floating-point
    number representing millions of U.S. dollars.
    """
    amount = _fetch_amount_by_label("total long-term debt 2013 kmp")
    if amount is None:
        raise ValueError("Total long-term debt 2013 KMP not found in DB")
    return amount


def get_current_maturities_of_long_term_debt_2013() -> float:
    """Return *Current maturities of long-term debt* for 2013 (in millions).

    This figure represents the portion of long-term obligations due within the
    next twelve months and is required to compute an aggregate debt measure
    inclusive of current maturities.
    """
    amount = _fetch_amount_by_label("current maturities of long-term debt 2013")
    if amount is None:
        raise ValueError("Current maturities of long-term debt 2013 not found in DB")
    return amount

###############################################################################
# (Optional) convenience tools that *could* be helpful in broader tasks        #
###############################################################################

def list_all_debt_labels() -> List[str]:
    """Return a list with every debt label stored in the database.

    While not necessary for computing the final answer, this tool allows an
    agent to inspect the available data set.  It may help the agent discover
    which more precise tools to call next.
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT label FROM debts ORDER BY id;")
    labels = [row[0] for row in cur.fetchall()]
    conn.close()
    return labels
