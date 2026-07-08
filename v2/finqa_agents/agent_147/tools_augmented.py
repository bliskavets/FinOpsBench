import sqlite3
from typing import List, Union, Optional, Tuple

"""
Augmented tools module.

These helper functions expose *domain-level* operations on top of the
`synthetic_finance.db` database created by `synthetic_db_generator_augmented.py`.
The idea is to provide the agent with composable building-blocks rather than
full SQL access.  Some of the tools are essential for answering the question
while others are merely distractors.
"""

DB_PATH = "synthetic_finance.db"

# ────────────────────────────────────────────────────────────────────────────────
# Internal SQL helpers – not exposed as tools
# ────────────────────────────────────────────────────────────────────────────────

def _fetchall(query: str, params: Tuple = ()) -> List[tuple]:
    """Run a SELECT and return *all* rows as a list of tuples."""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    con.close()
    return rows


def _fetch_single_value(query: str, params: Tuple = ()) -> Optional[Union[str, float, int]]:
    """Run a scalar SELECT and return the single value or *None*."""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    con.close()
    if row is None:
        return None
    return row[0]

# ────────────────────────────────────────────────────────────────────────────────
# Core tools for the lease commitments logic
# ────────────────────────────────────────────────────────────────────────────────

def list_period_labels() -> List[str]:
    """
    Return all period labels that exist in the database, e.g. ["2008", "2009", …].
    Useful for exploratory queries.
    """
    rows = _fetchall("SELECT label FROM periods ORDER BY period_id")
    return [r[0] for r in rows]


def get_asset_types_for_period(period_label: str) -> List[str]:
    """
    Given a period label (for example "2008") return the list of asset types
    (office, equipment, …) for which lease data exists in BOTH obligations and
    sublease income tables.  The intersection is used to guard against partial
    data.
    """
    query = (
        "SELECT DISTINCT lo.asset_type "
        "FROM lease_obligations lo "
        "JOIN sublease_income si USING (period_id, asset_type) "
        "JOIN periods p ON p.period_id = lo.period_id "
        "WHERE p.label = ?"
    )
    rows = _fetchall(query, (period_label,))
    return [r[0] for r in rows]


def get_rent_obligation(period_label: str, *, asset_type: Optional[str] = None) -> float:
    """
    Fetch the rent obligation amount (in millions) for a given period.  If
    *asset_type* is provided (e.g. "office"), only the obligation associated
    with that asset type is returned.  Otherwise the function returns the TOTAL
    obligation across all asset types for the period.
    """
    if asset_type is None:
        query = (
            "SELECT SUM(lo.obligation) "
            "FROM lease_obligations lo "
            "JOIN periods p ON p.period_id = lo.period_id "
            "WHERE p.label = ?"
        )
        value = _fetch_single_value(query, (period_label,))
    else:
        query = (
            "SELECT lo.obligation "
            "FROM lease_obligations lo "
            "JOIN periods p ON p.period_id = lo.period_id "
            "WHERE p.label = ? AND lo.asset_type = ?"
        )
        value = _fetch_single_value(query, (period_label, asset_type))

    if value is None:
        raise ValueError(f"No obligation data found for period '{period_label}' (asset={asset_type}).")
    return float(value)


def get_sublease_income(period_label: str, *, asset_type: Optional[str] = None) -> float:
    """
    Fetch the ABSOLUTE amount of sub-lease rental income (in millions) for a
    given period.  Semantics of *asset_type* mirror `get_rent_obligation`.
    """
    if asset_type is None:
        query = (
            "SELECT SUM(si.income) "
            "FROM sublease_income si "
            "JOIN periods p ON p.period_id = si.period_id "
            "WHERE p.label = ?"
        )
        value = _fetch_single_value(query, (period_label,))
    else:
        query = (
            "SELECT si.income "
            "FROM sublease_income si "
            "JOIN periods p ON p.period_id = si.period_id "
            "WHERE p.label = ? AND si.asset_type = ?"
        )
        value = _fetch_single_value(query, (period_label, asset_type))

    if value is None:
        raise ValueError(f"No sublease income found for period '{period_label}' (asset={asset_type}).")
    return float(value)


def calc_percentage(part: float, whole: float, *, decimals: int = 1) -> str:
    """
    Return a human-readable percentage string (e.g. "12.6%") representing
    `part / whole`, rounded to *decimals* decimal places.
    """
    if whole == 0:
        raise ZeroDivisionError("'whole' argument must be non-zero.")
    pct = round((part / whole) * 100, decimals)
    if decimals:
        fmt = f"{pct:.{decimals}f}%"
    else:
        fmt = f"{int(pct)}%"
    return fmt

# ────────────────────────────────────────────────────────────────────────────────
# Additional / distractor tools – NOT required for the target answer
# ────────────────────────────────────────────────────────────────────────────────

def get_parent_company_guarantee(year: int) -> float:
    """
    Return the amount of parent-company guarantees outstanding for a given fiscal
    year (in millions).  This data is NOT needed for the lease commitments
    question but exists to mirror the narrative footnote and to potentially
    mislead naive agents.
    """
    query = "SELECT amount FROM parent_company_guarantees WHERE fiscal_year = ?"
    value = _fetch_single_value(query, (year,))
    if value is None:
        raise ValueError(f"No guarantee record found for fiscal year {year}.")
    return float(value)


def random_finance_tip() -> str:
    """Return a random trivia string about lease accounting (harmless filler)."""
    return (
        "IFRS 16 replaced the distinction between operating and finance leases "
        "for lessees, bringing most lease liabilities onto the balance sheet."
    )
