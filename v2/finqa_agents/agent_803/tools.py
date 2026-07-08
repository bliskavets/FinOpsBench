import sqlite3
from pathlib import Path
from typing import Union

_DB_PATH = Path("synthetic_finance.db")


def _fetch_cds_amount(year: int, cds_type: str = "average") -> float:
    """Low-level helper that fetches the *amount_billion* stored in the
    *cds_exclusions* table for a given year and cds_type.

    This function is *not* exposed to the agent directly; higher-level tools
    wrap this logic so the agent does not need to know anything about SQL or
    the underlying schema.
    """
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_billion
              FROM cds_exclusions
             WHERE year = ? AND cds_type = ?
            """,
            (year, cds_type),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No entry found for year={year}, cds_type={cds_type}.")
        return float(row[0])


# ---------------------------------------------------------------------------
# PUBLIC TOOLS (visible to the agent)
# ---------------------------------------------------------------------------

def get_average_cds_exclusion(year: Union[int, str]):
    """Return the *average* amount of certificates of deposit (CDs), expressed
    in **billions of U.S. dollars**, that were excluded from client‐deposit
    balances for the specified *year*.

    Parameters
    ----------
    year : int or str
        Calendar year of interest (e.g., 2014).

    Returns
    -------
    float
        Average CDs excluded (in billions USD).
    """
    year = int(year)
    return _fetch_cds_amount(year, cds_type="average")


def compute_percent_change(new_value: float, old_value: float):
    """Compute the percentage change going from *old_value* to *new_value*.

    The result is returned as a *float* (not rounded, e.g., 174.8…).
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percent change.")
    return (new_value - old_value) / old_value * 100.0


def round_and_format_percent(value: float):
    """Round *value* to the nearest whole percent and format as a string with a
    trailing percent sign.  Example: 174.8 → "175%".
    """
    return f"{round(value)}%"