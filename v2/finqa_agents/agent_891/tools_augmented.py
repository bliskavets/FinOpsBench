import sqlite3
from typing import List, Dict, Tuple

DB_PATH = "synthetic_finance.db"  # the DB produced by synthetic_db_generator_augmented.py

###############################################################################
# Internal helpers
###############################################################################

def _query_all(sql: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only query and return all fetched rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchall()


def _query_single(sql: str, params: Tuple = ()):  # noqa: ANN001 – flexible
    """Return the first column of the *first* row for the given query."""
    rows = _query_all(sql, params)
    if not rows:
        raise ValueError("No data returned from database for supplied parameters")
    return rows[0][0]

###############################################################################
# Public tool functions – these are the only functions that the agent will see
###############################################################################

def list_fiscal_years_with_transactions() -> List[int]:
    """
    Return every distinct fiscal year for which at least one repurchase
    transaction exists in the database, sorted ascending.
    """
    rows = _query_all(
        "SELECT DISTINCT fiscal_year FROM repurchase_transactions ORDER BY fiscal_year"
    )
    return [int(r[0]) for r in rows]


def get_repurchase_transactions(year: int) -> List[Dict]:
    """
    Retrieve granular repurchase transactions executed in *year*.

    Each element in the returned list is a dictionary with the keys:
    - txn_id (int)
    - program_id (int)
    - shares (int)
    - cost (float)
    - type (str | None)
    """
    rows = _query_all(
        """
        SELECT txn_id, program_id, shares_repur, aggregate_cost, repurchase_type
        FROM repurchase_transactions
        WHERE fiscal_year = ?
        """,
        (year,),
    )
    result: List[Dict] = []
    for txn_id, program_id, shares, cost, rtype in rows:
        result.append(
            {
                "txn_id": int(txn_id),
                "program_id": int(program_id),
                "shares": int(shares),
                "cost": float(cost),
                "type": rtype,
            }
        )
    return result


def calculate_average_price(total_cost: float, total_shares: int) -> float:
    """Return *total_cost / total_shares* protecting against division by zero."""
    if total_shares == 0:
        raise ZeroDivisionError("total_shares cannot be zero when computing an average price")
    return total_cost / total_shares


def calculate_percentage_change(old_price: float, new_price: float) -> float:
    """Standard percentage-change formula: (new - old)/old * 100."""
    if old_price == 0:
        raise ZeroDivisionError("old_price cannot be zero when computing percentage change")
    return (new_price - old_price) / old_price * 100.0

###############################################################################
# Distraction / supplemental tools – useful for noise, not required to answer
###############################################################################

def get_program_authorised_amount(program_id: int) -> float:
    """
    Return the dollar amount that the board authorised for a given repurchase
    program.  *This tool is **not** necessary to solve the stated question but
    is included to enlarge the tool surface and potentially lure a naïve
    agent down an irrelevant path.*
    """
    return float(
        _query_single(
            "SELECT authorised_amount FROM repurchase_programs WHERE program_id = ?",
            (program_id,),
        )
    )
