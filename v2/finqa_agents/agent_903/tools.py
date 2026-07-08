import sqlite3
from typing import List, Tuple

_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper (internal)
# ---------------------------------------------------------------------------

def _fetch_single_amount(lease_type: str, year_label: str) -> int:
    """Return the *amount_millions* stored in the database for the given
    lease type and year label. This is an internal helper – agents are
    encouraged to use the public tool-functions that wrap it.
    """
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(
            """
            SELECT amount_millions
            FROM lease_payments
            WHERE lease_type = ? AND year_label = ?
            """,
            (lease_type, year_label),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No amount found for lease_type='{lease_type}', year_label='{year_label}'.")
        return int(row[0])
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public TOOL FUNCTIONS – these are exposed to the agent
# ---------------------------------------------------------------------------

def get_operating_lease_amount_for_year(year_label: str) -> int:
    """
    Retrieve the scheduled payment amount (in millions of dollars) for
    OPERATING leases that is due in *year_label*.

    Parameters
    ----------
    year_label : str
        The label of the period you are interested in, e.g. "2010", "2011",
        "later years", or "total minimum lease payments".

    Returns
    -------
    int
        The amount in millions of dollars.
    """
    return _fetch_single_amount("operating", year_label)


def get_total_minimum_operating_lease_payments() -> int:
    """
    Return the total minimum lease payments for OPERATING leases (in millions
    of dollars) as disclosed in the schedule.
    """
    return _fetch_single_amount("operating", "total minimum lease payments")


def get_capital_lease_amount_for_year(year_label: str) -> int:
    """
    Retrieve the scheduled payment amount (in millions of dollars) for CAPITAL
    leases for the specified *year_label*.

    This function is available for completeness and for potential comparative
    analyses; it is *not* required to answer the current-liability question
    regarding operating leases.
    """
    return _fetch_single_amount("capital", year_label)

# ---------------------------------------------------------------------------
# Convenience function (could also be used by an agent)
# ---------------------------------------------------------------------------

def list_available_year_labels(lease_type: str) -> List[Tuple[str, int]]:
    """
    List all (year_label, amount) pairs that exist in the database for the
    given lease_type ("operating" or "capital"). This can help an agent to
    explore the data without making assumptions about which labels are
    present.
    """
    if lease_type not in {"operating", "capital"}:
        raise ValueError("lease_type must be either 'operating' or 'capital'.")
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(
            "SELECT year_label, amount_millions FROM lease_payments WHERE lease_type = ? ORDER BY id;",
            (lease_type,),
        )
        return [(row[0], int(row[1])) for row in cur.fetchall()]
    finally:
        conn.close()