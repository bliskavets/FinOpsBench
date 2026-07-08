import sqlite3
from typing import List, Union

# ---------------------------------------------------------------------------
# This module exposes a richer set of tools that sit on top of the *augmented*
# synthetic_finance.db produced by `synthetic_db_generator_augmented.py`.
# They deliberately require the caller to chain several calls in order to
# reach the two numeric facts needed for the target question.  Additional
# helper tools are included to increase the branching factor and thereby make
# the environment more challenging for agentic planners.
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # expected location of the SQLite database

###############################################################################
# Internal helpers (NOT exposed to the agent)                                 #
###############################################################################

def _connect():
    """Return a fresh SQLite connection (row factory set to tuple)."""
    return sqlite3.connect(DB_PATH)


def _fetch_one(cur, query: str, params: tuple) -> Union[tuple, None]:
    cur.execute(query, params)
    return cur.fetchone()

###############################################################################
# Exposed tools                                                               #
###############################################################################

def get_company_id(company_name: str) -> int:
    """Return the internal `company_id` for the given company name.

    This is a common starting point for filtering subsequent queries.
    Raises ValueError if the company cannot be found.
    """
    con = _connect()
    cur = con.cursor()
    row = _fetch_one(cur, "SELECT company_id FROM companies WHERE lower(name)=lower(?)", (company_name,))
    con.close()

    if row is None:
        raise ValueError(f"Company '{company_name}' not found in DB")
    return int(row[0])


def get_fiscal_year_id(year: int) -> int:
    """Return the internal `fiscal_year_id` for a given calendar year."""
    con = _connect()
    cur = con.cursor()
    row = _fetch_one(cur, "SELECT fiscal_year_id FROM fiscal_years WHERE yr=?", (year,))
    con.close()

    if row is None:
        raise ValueError(f"Fiscal year '{year}' not found in DB")
    return int(row[0])


def list_debt_item_descriptions(company_id: int, fiscal_year_id: int) -> List[str]:
    """Return a list with all debt item descriptions for the specified
    (company, fiscal year) pair.  Useful for exploration or verification.
    """
    con = _connect()
    cur = con.cursor()
    cur.execute(
        """
        SELECT description
        FROM debt_items
        WHERE company_id=? AND fiscal_year_id=?
        ORDER BY description
        """,
        (company_id, fiscal_year_id),
    )
    rows = [r[0] for r in cur.fetchall()]
    con.close()
    return rows


def get_debt_item_id(company_id: int, fiscal_year_id: int, description_keyword: str) -> int:
    """Return the `debt_item_id` whose description *contains* the supplied
    keyword (case-insensitive) for the specified company and fiscal year.
    If multiple rows match, the first one (arbitrary order) is returned.
    Raises ValueError if nothing matches.
    """
    con = _connect()
    cur = con.cursor()
    cur.execute(
        """
        SELECT debt_item_id
        FROM debt_items
        WHERE company_id=?
          AND fiscal_year_id=?
          AND lower(description) LIKE '%' || lower(?) || '%'
        LIMIT 1
        """,
        (company_id, fiscal_year_id, description_keyword),
    )
    row = cur.fetchone()
    con.close()

    if row is None:
        raise ValueError(
            f"Debt item with keyword '{description_keyword}' not found for company_id={company_id} fiscal_year_id={fiscal_year_id}"
        )
    return int(row[0])


def get_debt_amount(debt_item_id: int, column_index: int = 1) -> float:
    """Return the numeric amount (USD millions) for the given `debt_item_id`
    and `column_index` (1 = first column, 2 = second column)."""
    if column_index not in (1, 2):
        raise ValueError("column_index must be 1 or 2")

    con = _connect()
    cur = con.cursor()
    row = _fetch_one(
        cur,
        "SELECT amount FROM debt_amounts WHERE debt_item_id=? AND column_index=?",
        (debt_item_id, column_index),
    )
    con.close()

    if row is None:
        raise ValueError(f"Amount not found for debt_item_id={debt_item_id} column_index={column_index}")
    return float(row[0])


def calculate_percentage(numerator: float, denominator: float, decimal_places: int = 1) -> str:
    """Generic helper to compute *numerator / denominator* as a percentage.

    The result is *truncated* (toward zero) to the requested number of decimal
    places and returned as a string with a trailing '%' sign.
    Example:  calculate_percentage(-1263.3, 10282.8, 1) -> "-12.2%".
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing percentage")

    pct = numerator / denominator * 100
    factor = 10 ** decimal_places
    truncated = int(pct * factor) / factor
    return f"{truncated}%"

###############################################################################
# Additional (distractor) tools                                               #
###############################################################################

def get_total_debt_for_company_year(company_name: str, year: int, column_index: int = 1) -> float:
    """Return the *sum* of all debt amounts recorded for the specified
    company/year in the chosen column.  This function is *not* required to
    answer the main question but may appear tempting to a less careful agent.
    """
    comp_id = get_company_id(company_name)
    fy_id = get_fiscal_year_id(year)

    con = _connect()
    cur = con.cursor()
    cur.execute(
        """
        SELECT SUM(da.amount)
        FROM debt_items di
        JOIN debt_amounts da USING(debt_item_id)
        WHERE di.company_id=? AND di.fiscal_year_id=? AND da.column_index=?
        """,
        (comp_id, fy_id, column_index),
    )
    total = cur.fetchone()[0]
    con.close()
    return 0.0 if total is None else float(total)
