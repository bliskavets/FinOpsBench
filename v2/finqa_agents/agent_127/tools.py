import sqlite3

# All tools connect to the *initial* (non-augmented) synthetic database that
# gets produced by `synthetic_db_generator.py` and stored under the default
# name `synthetic_finance.db` in the working directory.  We keep the connection
# logic in a tiny helper so every tool call is fully self-contained (this is
# easier for stateless execution environments).

_DB_PATH = "synthetic_finance.db"


def _get_conn():
    """Return a *new* SQLite connection to the finance DB (autocommit off)."""
    return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# TOOL 1: retrieve allowance for loan losses (at **beginning** of year)
# ---------------------------------------------------------------------------

def get_beginning_allowance_for_year(year: int) -> int:
    """
    Return the allowance for loan losses *at the beginning of the given year*.

    Parameters
    ----------
    year : int
        The fiscal year whose opening allowance figure (in millions of USD)
        should be returned.  Only integer years present in the database are
        accepted.

    Returns
    -------
    int
        The allowance amount in **millions** of USD.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_millions FROM loan_loss_allowance WHERE year = ?",
            (year,),
        )
        row = cur.fetchone()

    if row is None:
        raise ValueError(f"No allowance data available for year {year}.")

    return row[0]


# ---------------------------------------------------------------------------
# TOOL 2: helper to compute % change between two numeric values
# ---------------------------------------------------------------------------

def percentage_change(old_value: int, new_value: int) -> str:
    """
    Compute the percentage change from *old_value* to *new_value*.

    The formula used is ((new - old) / old) * 100.  The result is rounded to
    the nearest whole percent and returned as a string with a trailing '%'.

    Example
    -------
    >>> percentage_change(100, 120)
    '20%'
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from zero.")

    pct = (new_value - old_value) / old_value * 100
    pct_rounded = int(round(pct))
    return f"{pct_rounded}%"