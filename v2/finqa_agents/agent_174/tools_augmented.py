import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
Augmented tools to interact (read-only) with the synthetic_finance.db created
by `synthetic_db_generator_augmented.py`.

Design principles
=================
1.  Abstractions only – no raw SQL access for the agent.  All SQL is hidden
    inside these helper functions.
2.  Multi-hop friendly – the information required to answer the target
    question (percentage of purchase obligations for 2010) is *not* exposed by
    a single call.  Instead, the agent must:
       a)   Resolve the category code for the human readable name
       b)   Fetch each committed sub-amount for that category & year
       c)   Aggregate the sub-amounts
       d)   Retrieve the total contractual obligations for the same year
       e)   Compute the percentage
3.  Distractors – extra helper functions are provided that surface irrelevant
    data (e.g. "expected" rather than "committed" amounts) to increase the
    reasoning depth and the potential for model error.
"""

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###########################################################
# Low-level helpers (private)
###########################################################

def _ro_connection():
    """Return a read-only SQLite connection to the synthetic DB."""
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _fetchall(query: str, params: Tuple = ()) -> List[sqlite3.Row]:
    with _ro_connection() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        return cur.fetchall()

###########################################################
# Public tool functions – these are the API an agent can use
###########################################################

# 1) CATEGORY DISCOVERY

def get_category_code(category_name: str) -> str:
    """Return the short *code* (e.g. "PUR") for a given obligation category name.

    Parameters
    ----------
    category_name : str
        The canonical name as it appears in filings, e.g. "purchase_obligations".

    Returns
    -------
    str
        The 3-letter category code.  Raises ValueError if the name is unknown.
    """
    rows = _fetchall(
        "SELECT code FROM obligation_categories WHERE name = ?", (category_name,)
    )
    if not rows:
        raise ValueError(f"Unknown category name: {category_name}")
    return rows[0]["code"]

# 2) DETAIL RETRIEVAL (COMMITTED)

def list_committed_amounts(category_code: str, fiscal_year: int) -> List[Tuple[str, float]]:
    """Return *all* committed sub-category amounts for a given category & year.

    Each row consists of (subcategory, amount_mm).
    """
    rows = _fetchall(
        """
        SELECT d.subcategory, d.amount_mm
        FROM obligations_detail d
        JOIN obligation_categories c ON c.id = d.category_id
        WHERE c.code = ? AND d.fiscal_year = ? AND d.commitment_type = 'committed'
        """,
        (category_code, fiscal_year),
    )
    return [(row["subcategory"], row["amount_mm"]) for row in rows]

# 3) DISTRACTOR – EXPECTED (NON-COMMITTED) AMOUNTS

def list_expected_amounts(category_code: str, fiscal_year: int) -> List[Tuple[str, float]]:
    """Return *expected* (non-committed) obligations for a category & year.
    This data is *not* part of aggregate contractual obligations but is
    provided to increase the search space.
    """
    rows = _fetchall(
        """
        SELECT d.subcategory, d.amount_mm
        FROM obligations_detail d
        JOIN obligation_categories c ON c.id = d.category_id
        WHERE c.code = ? AND d.fiscal_year = ? AND d.commitment_type = 'expected'
        """,
        (category_code, fiscal_year),
    )
    return [(row["subcategory"], row["amount_mm"]) for row in rows]

# 4) TOTAL AGGREGATE OBLIGATIONS

def get_total_obligations(fiscal_year: int) -> float:
    """Return the company’s *total* aggregate contractual obligations for `fiscal_year`.
    Result is expressed in millions of dollars.
    """
    rows = _fetchall(
        "SELECT total_mm FROM obligations_totals WHERE fiscal_year = ?", (fiscal_year,)
    )
    if not rows:
        raise ValueError(f"No total recorded for fiscal_year={fiscal_year}")
    return rows[0]["total_mm"]

# 5) SIMPLE NUMERIC UTILITIES (encourage multi-hop)

def sum_amounts(amounts: List[float]) -> float:
    """Return the arithmetic sum of a list of floats."""
    return float(sum(amounts))


def calculate_percentage(numerator: float, denominator: float, round_to: int = 0) -> float:
    """Compute (numerator / denominator) * 100.0 and optionally round.

    Parameters
    ----------
    numerator, denominator : float
    round_to : int, default 0
        Number of decimal places to round to.  The default of 0 means the
        result is rounded to a whole number.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator must be non-zero for percentage calculation.")
    pct = (numerator / denominator) * 100.0
    return round(pct, round_to)

###########################################################
# Convenience / debug – not intended for agent use in plan
###########################################################

def _demo():
    """Quick self-test when this file is executed directly."""
    pur_code = get_category_code("purchase_obligations")
    committed = list_committed_amounts(pur_code, 2010)
    total_amt = get_total_obligations(2010)
    pur_total = sum_amounts([amt for _, amt in committed])
    pct = calculate_percentage(pur_total, total_amt)
    print(f"Purchase obligations (committed) 2010: {pur_total} mm")
    print(f"Total obligations 2010: {total_amt} mm")
    print(f"Percentage: {pct}%")


if __name__ == "__main__":
    _demo()