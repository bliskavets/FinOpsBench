import sqlite3
from typing import List, Dict, Tuple, Any

"""
Augmented domain-specific helper tools that wrap the underlying SQLite
`synthetic_finance.db` database created by `synthetic_db_generator_augmented.py`.

The agent is *not* allowed to query the database directly – it must rely on the
functions defined here.  Several tools expose information that is irrelevant to
the final task in order to increase the search space and make the environment
harder.  Only a subset of the tools is strictly required to obtain the correct
answer.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)                                
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple[Any, ...] = ()) -> Any:
    """Run *query* and return the first column of the first row."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no rows – check input arguments.")
        return row[0]

def _fetch_all(query: str, params: Tuple[Any, ...] = ()) -> List[Tuple]:
    with sqlite3.connect(DB_PATH) as conn:
        return list(conn.execute(query, params).fetchall())

# ---------------------------------------------------------------------------
# Tools that are potentially useful for the target question                  
# ---------------------------------------------------------------------------

def list_years_with_fuel_stats() -> List[int]:
    """Return a sorted list of years for which flight-fuel statistics exist."""
    rows = _fetch_all("SELECT year FROM flight_fuel_consumption ORDER BY year;")
    return [r[0] for r in rows]


def get_fuel_expense_millions(year: int) -> float:
    """Return the aircraft fuel expense (USD millions) for *year*."""
    query = "SELECT fuel_expense_mil FROM flight_fuel_consumption WHERE year = ?;"
    return float(_fetch_one(query, (year,)))


def get_fuel_share_percentage(year: int) -> float:
    """Return how large a share of total operating expenses fuel represented (%)."""
    query = "SELECT fuel_percent_of_opexp FROM fuel_cost_ratio WHERE year = ?;"
    return float(_fetch_one(query, (year,)))


def compute_total_operating_expenses(fuel_expense_mil: float, fuel_share_pct: float) -> float:
    """Derive total operating expenses (USD millions) from the two inputs.

    Formula:  total_opex = fuel_expense / (fuel_share_pct / 100)
    """
    if fuel_share_pct == 0:
        raise ValueError("Fuel share percentage may not be zero.")
    return fuel_expense_mil / (fuel_share_pct / 100.0)

# ---------------------------------------------------------------------------
# Distraction / informational tools (not required to answer the question)    
# ---------------------------------------------------------------------------

def get_average_crude_oil_price(year: int) -> float:
    """Return the average crude oil price (USD/bbl) for *year* (irrelevant)."""
    query = "SELECT avg_crude_oil_price FROM oil_market WHERE year = ?;"
    return float(_fetch_one(query, (year,)))


def list_operating_expense_components(year: int) -> List[Tuple[str, float]]:
    """Return the expense breakdown for *year* as (component, USD millions) pairs."""
    rows = _fetch_all(
        "SELECT component, expense_mil FROM operating_expense_components WHERE year = ? ORDER BY component;",
        (year,),
    )
    return [(r[0], float(r[1])) for r in rows]


def get_total_revenue(year: int) -> float:
    """Return the total revenue figure (USD millions) for *year* (distractor)."""
    query = "SELECT value_mil FROM financial_metrics WHERE year = ? AND metric = 'Total_Revenue';"
    return float(_fetch_one(query, (year,)))


__all__ = [
    # Core, potentially useful tools
    "list_years_with_fuel_stats",
    "get_fuel_expense_millions",
    "get_fuel_share_percentage",
    "compute_total_operating_expenses",
    # Distractors
    "get_average_crude_oil_price",
    "list_operating_expense_components",
    "get_total_revenue",
]
