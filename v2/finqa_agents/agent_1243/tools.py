import sqlite3
from typing import Union

# -----------------------------------------------------------------------------
# tools.py – Abstractions the agent can call
# -----------------------------------------------------------------------------
# The agent is NOT allowed raw SQL.  All information relevant for solving the
# task must be retrieved through the curated helper-functions below.
# Each function includes a docstring that will be exposed to the agent so it
# understands what the tool does and what arguments are expected.
# -----------------------------------------------------------------------------

_DB_PATH = "synthetic_finance.db"  # default location produced by generator


def _fetch_count(membership_type: str, column: str) -> int:
    """Internal helper – query a single integer cell from the database."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT {col}
          FROM commercial_medical_membership
         WHERE membership_type = ?
        """.format(col=column),
        (membership_type,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Unknown membership_type '{membership_type}' or column '{column}'.")
    return row[0]


# -----------------------------------------------------------------------------
# Public tools – these will be registered with the agent
# -----------------------------------------------------------------------------

def get_commercial_medical_membership(membership_type: str) -> int:
    """Return the commercial medical membership count for the given membership_type.

    Parameters
    ----------
    membership_type : str
        One of: "fully_insured", "aso", or "total".
    Returns
    -------
    int
        Number of commercial medical members for the requested membership type.
    """
    return _fetch_count(membership_type, "commercial_medical_membership")


def get_total_commercial_medical_membership() -> int:
    """Return the total commercial medical membership across all products."""
    return _fetch_count("total", "commercial_medical_membership")


def calculate_percentage(part: Union[int, float], whole: Union[int, float], precision: int = 2) -> str:
    """Calculate (part / whole) * 100 and format it as a percentage string.

    Parameters
    ----------
    part : int | float
        Numerator value
    whole : int | float
        Denominator value
    precision : int, optional
        Number of decimal places to include in the resulting string, by default 2.

    Returns
    -------
    str
        e.g. "54.65%"
    """
    if whole == 0:
        raise ZeroDivisionError("'whole' must be non-zero to compute a percentage.")
    pct = part / whole * 100
    return f"{pct:.{precision}f}%"


__all__ = [
    "get_commercial_medical_membership",
    "get_total_commercial_medical_membership",
    "calculate_percentage",
]