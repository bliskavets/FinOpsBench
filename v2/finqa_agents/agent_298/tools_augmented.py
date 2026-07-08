import sqlite3
from typing import List, Tuple, Union

DB_PATH = "synthetic_finance.db"  # location created by synthetic_db_generator_augmented.py

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    """Execute a SELECT that returns multiple rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple = ()) -> Union[Tuple, None]:
    """Execute a SELECT that should return a single row (first row is returned)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row

# ---------------------------------------------------------------------------
# TOOLS – accessible to the agent
# ---------------------------------------------------------------------------


def list_compensation_components(year: int) -> List[Tuple[str, float]]:
    """Return a list of (component, amount) tuples for stock-based compensation.

    Example output for 2015:
        [("options", 2.0), ("rsus", 8.0), ("espp", 1.0)]
    """
    rows = _fetchall(
        """
        SELECT component, amount
        FROM   compensation_components
        WHERE  year = ?
        ORDER  BY component ASC;
        """,
        (year,),
    )
    return [(str(r[0]), float(r[1])) for r in rows]


def get_component_amount(year: int, component: str) -> float:
    """Return the monetary amount for a single compensation *component* for a given year."""
    row = _fetchone(
        """
        SELECT amount
        FROM   compensation_components
        WHERE  year = ?
          AND  LOWER(component) = LOWER(?);
        """,
        (year, component),
    )
    if row is None:
        raise ValueError(f"Component '{component}' not found for year {year}.")
    return float(row[0])


def compute_sum(numbers: List[float]) -> float:
    """Return the sum of a list of numbers."""
    return float(sum(numbers))


def get_stock_comp_total_via_view(year: int) -> float:
    """Retrieve *total* stock compensation for a year using the pre-defined SQL view.

    This provides a one-hop shortcut but still requires the agent to know the
    correct view name.
    """
    row = _fetchone(
        """
        SELECT total_stock_compensation
        FROM   v_stock_comp_totals
        WHERE  year = ?;
        """,
        (year,),
    )
    if row is None:
        raise ValueError(f"Total stock compensation not found for year {year}.")
    return float(row[0])


def list_tax_benefits(year: int) -> List[Tuple[str, float]]:
    """Return all tax benefit (benefit_type, amount) pairs for the specified year."""
    rows = _fetchall(
        """
        SELECT benefit_type, amount
        FROM   tax_benefits
        WHERE  year = ?
        ORDER  BY benefit_type ASC;
        """,
        (year,),
    )
    return [(str(r[0]), float(r[1])) for r in rows]


def get_tax_benefit_amount(year: int, benefit_type: str = "stock_comp") -> float:
    """Return the amount for a specific *benefit_type* (e.g., 'stock_comp')."""
    row = _fetchone(
        """
        SELECT amount
        FROM   tax_benefits
        WHERE  year = ?
          AND  LOWER(benefit_type) = LOWER(?);
        """,
        (year, benefit_type),
    )
    if row is None:
        raise ValueError(
            f"Benefit type '{benefit_type}' not found for year {year}."
        )
    return float(row[0])


def absolute_value(value: float) -> float:
    """Return the absolute value of *value* (helper for agents that need it)."""
    return float(abs(value))


def compute_rate(numerator: float, denominator: float, as_percentage: bool = True) -> float:
    """Utility to compute a rate = numerator / denominator.

    When *as_percentage* is True (default), returns the value multiplied by 100.
    """
    if denominator == 0:
        raise ZeroDivisionError("Cannot divide by zero while computing a rate.")
    ratio = numerator / denominator
    return ratio * 100.0 if as_percentage else ratio

# ---------------------------------------------------------------------------
# Distractor tools (not useful for the final answer but plausible sounding)
# ---------------------------------------------------------------------------


def get_department_salary_total(department_name: str) -> float:
    """Return total salary expense for a department (NOT NEEDED for the target task)."""
    row = _fetchone(
        """
        SELECT SUM(salary)
        FROM   employees e
        JOIN   departments d ON d.dept_id = e.dept_id
        WHERE  LOWER(d.name) = LOWER(?);
        """,
        (department_name,),
    )
    return float(row[0] or 0.0)


def get_other_expenses(year: int, category: str) -> float:
    """Return amount of 'other' expenses for a given year and category (distractor)."""
    row = _fetchone(
        """
        SELECT SUM(amount)
        FROM   other_expenses
        WHERE  year = ? AND LOWER(category) = LOWER(?);
        """,
        (year, category),
    )
    return float(row[0] or 0.0)

# ---------------------------------------------------------------------------

__all__ = [
    # Core tools needed to reach the answer
    "list_compensation_components",
    "get_component_amount",
    "compute_sum",
    "get_stock_comp_total_via_view",
    "list_tax_benefits",
    "get_tax_benefit_amount",
    "absolute_value",
    "compute_rate",
    # Distractor tools
    "get_department_salary_total",
    "get_other_expenses",
]