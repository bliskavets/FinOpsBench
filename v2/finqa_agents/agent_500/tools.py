import sqlite3
from functools import lru_cache
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"

#######################################################################
# Internal helper (not exposed to the agent)                          #
#######################################################################

def _get_connection():
    """Return a cached SQLite connection to the synthetic database."""
    # Using lru_cache so every import only opens one connection.
    @lru_cache(maxsize=1)
    def _connect():
        return sqlite3.connect(DB_PATH)

    return _connect()

#######################################################################
# Publicly exposed tools                                              #
#######################################################################

def list_all_maturity_labels() -> List[str]:
    """Return all maturity buckets that exist in the database.

    The labels correspond to the year in which the specific portion of the
    non-recourse debt becomes due (e.g. "2011", "2012", "thereafter", "total").
    """
    con = _get_connection()
    cur = con.cursor()
    cur.execute("SELECT maturity_label FROM maturities ORDER BY maturity_label;")
    return [row[0] for row in cur.fetchall()]


def get_amount_for_maturity(label: str) -> float:
    """Return the debt amount (in millions USD) associated with a maturity label.

    Parameters
    ----------
    label : str
        One of the labels returned by list_all_maturity_labels(), e.g. "2011".

    Returns
    -------
    float
        The amount in millions of USD. Raises ValueError if the label does not
        exist.
    """
    con = _get_connection()
    cur = con.cursor()
    cur.execute(
        "SELECT amount_millions FROM maturities WHERE maturity_label = ?;", (label,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Maturity label '{label}' not found in database")
    return row[0]


def get_total_non_recourse_debt() -> float:
    """Return the total non-recourse debt outstanding (in millions USD)."""
    return get_amount_for_maturity("total")

#######################################################################
# Convenience tool (optional hop)                                     #
#######################################################################

def identify_current_maturity_labels(as_of_year: int) -> List[str]:
    """Identify which maturity buckets should be classified as *current*.

    Current maturities are the portions of debt that fall due within the next
    12 months following the fiscal year-end provided in *as_of_year*.

    For example, if *as_of_year* is 2010, the function returns ["2011"].
    If no bucket satisfies the rule, an empty list is returned.
    """

    # The database stores labels as strings; we treat those that are pure digits
    # as years and ignore textual buckets like "thereafter" and "total".
    labels = list_all_maturity_labels()
    current_labels: List[str] = []
    for lbl in labels:
        if lbl.isdigit():
            if int(lbl) == as_of_year + 1:
                current_labels.append(lbl)
    return current_labels
