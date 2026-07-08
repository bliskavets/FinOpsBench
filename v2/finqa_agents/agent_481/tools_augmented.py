import sqlite3
from typing import List, Tuple, Any

# ---------------------------------------------------------------------------
# Path to the SQLite database produced by `synthetic_db_generator_augmented.py`
# ---------------------------------------------------------------------------
DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helpers (kept *internal* – not exposed as tools)
# ---------------------------------------------------------------------------

def _fetch_all(query: str, params: Tuple[Any, ...] = ()) -> List[Tuple]:
    """Return *all* rows yielded by *query* executed with *params*."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


def _fetch_one(query: str, params: Tuple[Any, ...] = ()) -> Any:
    """Return the **first column** of the first row produced by *query*."""
    rows = _fetch_all(query, params)
    if not rows:
        raise ValueError("No data returned for query: %s – params: %s" % (query, params))
    return rows[0][0]

# ---------------------------------------------------------------------------
# Public tools   –   all functions below will be visible to the LLM agent
# ---------------------------------------------------------------------------

# == Discovery helpers ========================================================

def list_restructuring_programs() -> List[str]:
    """
    Return every programme registered in *restructuring_programs*.
    Example output: ["Allied Integration", "Legacy Closure", ...]
    """
    rows = _fetch_all("SELECT program_name FROM restructuring_programs ORDER BY program_name;")
    return [r[0] for r in rows]


def list_years_with_charges(program_name: str) -> List[int]:
    """
    List the fiscal years for which *program_name* has one or more charge rows.
    """
    rows = _fetch_all(
        """
        SELECT DISTINCT fiscal_year
          FROM restructuring_charges rc
          JOIN restructuring_programs rp USING (program_id)
         WHERE rp.program_name = ?
         ORDER BY fiscal_year;
        """,
        (program_name,),
    )
    return [int(r[0]) for r in rows]

# == Charge retrieval =========================================================

def get_charge_breakdown(program_name: str, year: int) -> List[Tuple[str, float]]:
    """
    Return a list of tuples (category_name, amount_million) for *program_name*
    in the specified *year*.
    Example:
        >>> get_charge_breakdown("Allied Integration", 2009)
        [("Consulting", 21.1), ("Lease Termination", 18.8), ("Severance", 23.3)]
    """
    return [
        (cat, float(amt))
        for cat, amt in _fetch_all(
            """
            SELECT cc.category_name, rc.amount_million
              FROM restructuring_charges rc
              JOIN restructuring_programs rp USING (program_id)
              JOIN cost_categories      cc ON cc.category_id = rc.category_id
             WHERE rp.program_name = ?
               AND rc.fiscal_year  = ?;
            """,
            (program_name, year),
        )
    ]


def sum_numbers(values: List[float]) -> float:
    """Return the arithmetic sum of the numbers inside *values*."""
    return float(sum(values))


def get_total_restructuring_charges(program_name: str, year: int) -> float:
    """
    Convenience wrapper that returns the **total** restructuring charges (in
    million USD) for *program_name* in *year*.
    Internally it aggregates all cost categories for that period.
    """
    return float(
        _fetch_one(
            """
            SELECT SUM(amount_million)
              FROM restructuring_charges rc
              JOIN restructuring_programs rp USING (program_id)
             WHERE rp.program_name = ? AND rc.fiscal_year = ?;
            """,
            (program_name, year),
        )
    )

# == Financial metrics ========================================================

def get_financial_metric(metric_name: str, year: int) -> float:
    """
    Retrieve the *metric_name* value for the specified *year*.
    Example:
        get_financial_metric("diluted_earnings_per_share", 2008) → 0.75
    """
    metric_id = _fetch_one(
        "SELECT metric_id FROM financial_metrics WHERE metric_name = ?;", (metric_name,)
    )
    return float(
        _fetch_one(
            "SELECT value FROM financial_metric_values WHERE year = ? AND metric_id = ?;",
            (year, metric_id),
        )
    )


def get_diluted_eps(year: int) -> float:
    """Shorthand for get_financial_metric("diluted_earnings_per_share", year)."""
    return get_financial_metric("diluted_earnings_per_share", year)

# A distractor metric (not necessary for the answer)

def get_operating_income(year: int) -> float:
    """Return operating income (in million USD) for *year*.  Mostly a distraction."""
    return get_financial_metric("operating_income", year)

# == Generic maths utilities ==================================================

def compute_square_ratio(numerator: float, denominator: float) -> float:
    """Return (numerator / denominator) ** 2.  Raises ZeroDivisionError if needed."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator must be non-zero.")
    return (numerator / denominator) ** 2


def multiply(a: float, b: float) -> float:
    """Return a × b."""
    return a * b


def round_to_single_decimal(value: float) -> float:
    """Round *value* to one decimal place (e.g. 23.07 → 23.1)."""
    return round(value, 1)
