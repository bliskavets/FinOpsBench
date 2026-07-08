import sqlite3
from typing import Union

# -----------------------------------------------------------------------------
# tools.py  (Step 3)
# -----------------------------------------------------------------------------
# A minimal set of domain-specific tools that an agent can invoke in order to
# answer the target question.  Direct SQL access is **not** exposed; instead the
# tools present clear, human-readable operations that internally query the
# underlying SQLite database produced by `synthetic_db_generator.py`.
# -----------------------------------------------------------------------------

_DB_PATH = "synthetic_finance.db"  # default path the evaluation harness will use


def _fetch_single_value(query: str, params: tuple) -> Union[int, float]:
    """Helper that executes the query and returns a single scalar result."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query")
        return row[0]
    finally:
        conn.close()


# -----------------------------------------------------------------------------
# Public tools
# -----------------------------------------------------------------------------

def get_collateral_payment_amount(year: int, notch_level: str) -> int:
    """
    Retrieve the collateral or termination payment amount (in millions) that
    would have been required for the specified downgrade severity (``notch_level``)
    in the given ``year``.

    Parameters
    ----------
    year : int
        The calendar year of interest (e.g., 2013).
    notch_level : str
        Either "one" for a one-notch downgrade or "two" for a two-notch downgrade.

    Returns
    -------
    int
        The payment amount expressed in millions of dollars.
    """
    if notch_level not in {"one", "two"}:
        raise ValueError("notch_level must be either 'one' or 'two'")

    query = (
        "SELECT amount_millions FROM collateral_payments "
        "WHERE year = ? AND notch_level = ?"
    )
    return int(_fetch_single_value(query, (year, notch_level)))


def calculate_difference(high_value: int, low_value: int) -> int:
    """
    Compute the difference between two monetary amounts (in millions).

    This is intended to be used after retrieving the amounts for the two-notch
    and one-notch downgrade scenarios.  The function simply performs
    ``high_value - low_value``.
    """
    return high_value - low_value


__all__ = [
    "get_collateral_payment_amount",
    "calculate_difference",
]