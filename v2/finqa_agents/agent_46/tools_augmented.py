import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Path to the SQLite database produced by ``synthetic_db_generator_augmented``
# (the file lives in the same directory once the generation script is run).
# ---------------------------------------------------------------------------
DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper / internal utilities (NOT exported) ---------------------------------
# ---------------------------------------------------------------------------

def _fetch_one(cur: sqlite3.Cursor, query: str, params: Tuple) -> Optional[Tuple]:
    cur.execute(query, params)
    return cur.fetchone()

# ---------------------------------------------------------------------------
#                          PUBLIC TOOLING API                                
# ---------------------------------------------------------------------------

def list_available_compensation_plans() -> List[str]:
    """
    Return the *names* of every compensation‐related plan known to the
    company (e.g. Long-Term Incentive Plan, Executive Stock Option Plan, …).
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT plan_name FROM plans ORDER BY plan_name ASC;")
    plans = [row[0] for row in cur.fetchall()]
    conn.close()
    return plans


def get_internal_plan_identifier(plan_name: str) -> int:
    """
    Translate a human-readable *plan_name* to the company’s internal numeric
    identifier.  Raises ValueError if the plan cannot be found.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    row = _fetch_one(cur, "SELECT plan_id FROM plans WHERE plan_name = ?;", (plan_name,))
    conn.close()
    if row is None:
        raise ValueError(f"Unknown plan name: {plan_name!r}")
    return row[0]


def get_fiscal_year_identifier(year_number: int) -> int:
    """
    Convert a four-digit calendar year (e.g. 2012) to the internal *year_id*.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    row = _fetch_one(cur, "SELECT year_id FROM fiscal_years WHERE year_number = ?;", (year_number,))
    conn.close()
    if row is None:
        raise ValueError(f"Unknown fiscal year: {year_number}")
    return row[0]


def get_fiscal_quarter_identifier(quarter_num: int) -> int:
    """
    Map a quarter number (1–4) to the internal *quarter_id* used by the DB.
    """
    if quarter_num not in (1, 2, 3, 4):
        raise ValueError("quarter_num must be between 1 and 4, inclusive")
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    row = _fetch_one(cur, "SELECT quarter_id FROM fiscal_quarters WHERE quarter_num = ?;", (quarter_num,))
    conn.close()
    if row is None:
        raise RuntimeError("Quarter identifier lookup failed – database corrupted?")
    return row[0]


def fetch_units_granted(plan_id: int, year_id: int, quarter_id: int) -> int:
    """
    Given three internal identifiers (*plan_id*, *year_id*, *quarter_id*),
    return the number of units granted.  Raises an error if there is no
    matching grant record.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    row = _fetch_one(
        cur,
        """
        SELECT units_granted
        FROM grants
        WHERE plan_id = ? AND year_id = ? AND quarter_id = ?;
        """,
        (plan_id, year_id, quarter_id),
    )
    conn.close()
    if row is None:
        raise ValueError("No grant data found for the specified identifiers")
    return row[0]


def get_all_years_with_quarterly_grants(plan_id: int, quarter_num: int) -> List[int]:
    """
    For the supplied *plan_id* and *quarter_num*, return a list of **calendar
    years** (e.g. [2010, 2011, 2012]) for which grant data exists.  The list
    is sorted in ascending order.
    """
    quarter_id = get_fiscal_quarter_identifier(quarter_num)
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT fy.year_number
        FROM grants g
        JOIN fiscal_years fy ON fy.year_id = g.year_id
        WHERE g.plan_id = ? AND g.quarter_id = ?
        GROUP BY fy.year_number
        ORDER BY fy.year_number ASC;
        """,
        (plan_id, quarter_id),
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def compute_integer_average(values: List[int]) -> int:
    """
    Compute the arithmetic mean of *values* and round to the nearest whole
    number (standard Python rounding rules).
    """
    if not values:
        raise ValueError("Cannot compute an average of an empty list")
    return int(round(sum(values) / len(values)))

# ---------------------------------------------------------------------------
#                         DISTRACTOR / EXTRA TOOLS                            
# ---------------------------------------------------------------------------

def get_shares_repurchased(year_number: int) -> int:
    """
    Return the total number of shares the company repurchased during *year_number*.
    The information is unrelated to long-term incentive grants but may be useful
    for other financial analyses.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    row = _fetch_one(
        cur,
        """
        SELECT sr.shares_bought
        FROM stock_repurchases sr
        JOIN fiscal_years fy ON fy.year_id = sr.year_id
        WHERE fy.year_number = ?;
        """,
        (year_number,),
    )
    conn.close()
    if row is None:
        raise ValueError("No stock-repurchase data for the specified year")
    return row[0]


def get_employee_purchase_volume(employee_id: int, year_number: int) -> int:
    """
    For a given *employee_id* and *year_number*, return how many shares were
    bought via the Employee Stock Purchase Plan.  This is **not** necessary
    for solving the primary task and is provided as a potential distraction.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    row = _fetch_one(
        cur,
        """
        SELECT espp.shares_purchased
        FROM employee_stock_purchase_plan espp
        JOIN fiscal_years fy ON fy.year_id = espp.year_id
        WHERE espp.employee_id = ? AND fy.year_number = ?;
        """,
        (employee_id, year_number),
    )
    conn.close()
    if row is None:
        raise ValueError("No ESPP record for given employee/year")
    return row[0]

# Re-export for from‐tools import * convenience -----------------------------
__all__ = [
    "list_available_compensation_plans",
    "get_internal_plan_identifier",
    "get_fiscal_year_identifier",
    "get_fiscal_quarter_identifier",
    "fetch_units_granted",
    "get_all_years_with_quarterly_grants",
    "compute_integer_average",
    # Distractor tools
    "get_shares_repurchased",
    "get_employee_purchase_volume",
]