"""Augmented toolset for interacting with the synthetic finance database.
This module is intentionally richer – it offers a variety of narrowly-scoped
functions so that an agent must chain multiple calls to arrive at the final
answer.  A handful of unrelated helper tools are also exported to tempt the
agent down the wrong path.
"""

import sqlite3
from typing import List, Tuple, Optional

DB_PATH = "synthetic_finance.db"

############################
# Internal DB helpers      #
############################

def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a SELECT that is expected to return many rows."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows


def _fetch_one(query: str, params: Tuple = ()) -> Optional[Tuple]:
    """Run a SELECT that is expected to return at most one row."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    finally:
        conn.close()
    return row

############################
# Public tools – Financial #
############################

def list_report_ids(year: int, period: Optional[str] = None) -> List[int]:
    """Return the list of report_id for a given fiscal year.

    Args:
        year: 4-digit fiscal year, e.g. 2017.
        period: Optional period filter ("FY", "Q1", "12-31", …).  If omitted
                all periods are returned.
    """
    if period is None:
        rows = _fetch_all(
            "SELECT report_id FROM financial_reports WHERE year = ?", (year,)
        )
    else:
        rows = _fetch_all(
            "SELECT report_id FROM financial_reports WHERE year = ? AND period = ?",
            (year, period),
        )
    return [r[0] for r in rows]


def get_item_names_by_category(category: str = "Liquid Asset") -> List[str]:
    """Return all balance-sheet item names that belong to a given high-level category."""
    rows = _fetch_all(
        "SELECT item_name FROM item_categories WHERE category = ?", (category,)
    )
    return [r[0] for r in rows]


def get_item_value(report_id: int, item_name: str) -> float:
    """Fetch the value (in billions) of a balance-sheet item for the given report."""
    row = _fetch_one(
        """
        SELECT value_billion FROM balance_sheet_items
        WHERE report_id = ? AND item_name = ?
        """,
        (report_id, item_name),
    )
    if row is None:
        raise ValueError(f"Item '{item_name}' not found in report {report_id}")
    return row[0]


def sum_items(report_id: int, item_names: List[str]) -> float:
    """Utility wrapper – sums the values of multiple items for the same report."""
    total = 0.0
    for name in item_names:
        total += get_item_value(report_id, name)
    return total


def list_debt_types(report_id: int) -> List[str]:
    """Return all debt_type strings that exist for the specified report_id."""
    rows = _fetch_all(
        "SELECT DISTINCT debt_type FROM debt_issues WHERE report_id = ?",
        (report_id,),
    )
    return [r[0] for r in rows]


def get_debt_value(report_id: int, debt_type: str) -> float:
    """Fetch the value (in billions) of a particular debt type for a report."""
    row = _fetch_one(
        "SELECT value_billion FROM debt_issues WHERE report_id = ? AND debt_type = ?",
        (report_id, debt_type),
    )
    if row is None:
        raise ValueError(
            f"Debt type '{debt_type}' not found for report {report_id}"
        )
    return row[0]

############################
# Generic math helpers     #
############################

def compute_total(values: List[float]) -> float:
    """Return the arithmetic sum of the input list of floats."""
    return sum(values)


def compute_percentage(numerator: float, denominator: float, precision: int = 0) -> str:
    """Return (numerator / denominator) * 100 formatted with a % sign.

    Args:
        numerator: Value in the same units as the denominator.
        denominator: Non-zero.
        precision: Number of decimal places. 0 → rounded to nearest int.
    """
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when computing a percentage")
    pct = (numerator / denominator) * 100.0
    fmt = f"{{:.{precision}f}}%" if precision > 0 else "{:.0f}%"
    return fmt.format(pct)

############################
# Irrelevant / distractor  #
############################

def list_macro_scenarios() -> List[Tuple[int, str]]:
    """Return all macro scenarios that were pre-populated (distractor)."""
    rows = _fetch_all("SELECT scenario_id, name FROM macro_scenarios")
    return rows


def get_fx_rate(ccy: str, as_of_date: str) -> float:
    """Return the FX rate to USD for the requested currency and date (distractor)."""
    row = _fetch_one(
        "SELECT rate_to_usd FROM fx_rates_history WHERE ccy = ? AND as_of_date = ?",
        (ccy.upper(), as_of_date),
    )
    if row is None:
        raise ValueError("FX rate not available for the requested date")
    return row[0]
