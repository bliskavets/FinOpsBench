"""tools.py

A small set of high-level helper functions that an agent can invoke to
obtain specific pieces of information from the synthetic finance database
AND a utility for performing the required percentage-change math.

The database file is expected to be generated beforehand by
`synthetic_db_generator.py` and located in the same folder under the name
`synthetic_finance.db`.

Every function deliberately exposes only *one* focused capability so that
an agent needs to compose several calls (multi-hop reasoning) to arrive
at the final answer.
"""

import os
import sqlite3
from typing import Union

# ---------------------------------------------------------------------------
# Internal helper – not exposed as a tool on purpose (no leading underscore)
# ---------------------------------------------------------------------------

_DB_PATH = os.path.join(os.path.dirname(__file__), "synthetic_finance.db")


def _get_db_connection():
    """Return a readonly SQLite connection to the synthetic database."""
    # `check_same_thread=False` allows the connection to be reused from
    # different contexts if an advanced agent spawns threads.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True, check_same_thread=False)


# ---------------------------------------------------------------------------
# Public tool functions (these are the *only* APIs an agent can invoke)
# ---------------------------------------------------------------------------

def fetch_begin_balance_for_period(period: str) -> int:
    """Return the beginning balance (in thousands of USD) for the given period.

    Example period strings that are valid inputs include:
        "january 3 2015"
        "january 2 2016"
        "december 31 2016"

    The function will raise a ValueError if the period cannot be found.
    """
    with _get_db_connection() as conn:
        cur = conn.execute(
            "SELECT begin_balance FROM allowance_accounts WHERE LOWER(period)=LOWER(?) LIMIT 1;",
            (period,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown period '{period}'.")
        return int(row[0])


def fetch_end_balance_for_period(period: str) -> int:
    """Return the ending balance (in thousands of USD) for the given period.

    Semantics are identical to `fetch_begin_balance_for_period`, but the
    ending balance is returned instead.
    """
    with _get_db_connection() as conn:
        cur = conn.execute(
            "SELECT end_balance FROM allowance_accounts WHERE LOWER(period)=LOWER(?) LIMIT 1;",
            (period,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown period '{period}'.")
        return int(row[0])


def calculate_percentage_change(old_value: Union[int, float], new_value: Union[int, float]) -> float:
    """Compute the percentage change from `old_value` to `new_value`.

    The result is rounded to one decimal place.
    Positive values indicate an increase, negative values a decrease.
    """
    if old_value == 0:
        raise ValueError("Cannot compute percentage change because the old value is zero.")
    pct = (new_value - old_value) / old_value * 100
    return round(pct, 1)


# A convenience list that an agent orchestration framework may inspect to
# discover available callable tools.
__all__ = [
    "fetch_begin_balance_for_period",
    "fetch_end_balance_for_period",
    "calculate_percentage_change",
]