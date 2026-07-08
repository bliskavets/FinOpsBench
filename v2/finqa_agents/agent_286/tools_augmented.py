import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

"""
A richer toolset that operates on the *augmented* synthetic_finance.db produced
by `synthetic_db_generator_augmented.py`.

The design goal is to expose information in smaller, composable chunks so an
agent must chain multiple tool calls before it can obtain everything required
to answer the question:
    "In 2016 what is the anticipated percentage increase in the aircraft fuel
     expense?"

Key facts that are somewhere in the DB
--------------------------------------
1. Baseline fuel expense for the *mainline* division in 2015 – 6 226 M USD
2. Incremental 2016 cost for a *1-cent-per-gallon* jet-fuel price increase – 44 M USD

Useful retrieval path (≥3 hops)
==============================
• Hop-1  →  resolve the division-name "mainline" to its internal `division_id`.
• Hop-2  →  pull 2015 *fuel* expense for that division (gives the denominator).
• Hop-3  →  list sensitivity scenarios for 2016 and pick the one about
             "Jet-fuel price increase"; obtain the corresponding `scenario_id`.
• Hop-4  →  fetch the impact where `unit == "1 cent/gal"` (gives numerator).
• Hop-5  →  invoke an arithmetic helper to transform it into a percentage.

Some additional helper / distractor tools are provided as well.
"""

###############################################################################
# Internal helpers                                                            #
###############################################################################

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_connection():
    """Open a **read-only** SQLite connection to the finance database."""
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)

###############################################################################
# Public – division / expense utilities                                      #
###############################################################################

def get_division_id_by_name(name: str) -> int:
    """
    Translate a human-readable business division name (e.g. "mainline") into
    its internal numeric identifier stored in the database.
    """
    q = "SELECT division_id FROM divisions WHERE LOWER(name) = LOWER(?);"
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute(q, (name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown division name: {name!r}")
    return int(row[0])


def get_expense_components(division_id: int, fiscal_year: int) -> List[Tuple[str, float]]:
    """
    Return all expense components recorded for a given division and year.

    Returns a list of two-tuples: (component_name, amount_musd)
    """
    q = """
        SELECT component, amount_musd
        FROM expenses
        WHERE division_id = ? AND fiscal_year = ?
    """
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute(q, (division_id, fiscal_year))
        rows = cur.fetchall()
    return [(comp, float(val)) for comp, val in rows]


def get_specific_expense(division_id: int, fiscal_year: int, component: str) -> float:
    """
    Retrieve one particular expense component (e.g. "fuel") for a division
    and year. Returns the amount in millions of USD.
    """
    q = """
        SELECT amount_musd
        FROM expenses
        WHERE division_id = ? AND fiscal_year = ? AND LOWER(component) = LOWER(?)
    """
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute(q, (division_id, fiscal_year, component))
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No expense found (division_id={division_id}, year={fiscal_year}, component={component})"
        )
    return float(row[0])

###############################################################################
# Public – sensitivity scenario utilities                                    #
###############################################################################

def list_sensitivity_scenarios(fiscal_year: int, name_filter: Optional[str] = None) -> List[Tuple[int, str]]:
    """
    Return all sensitivity scenarios for a given year. If *name_filter* is
    provided, any scenario whose name contains the (case-insensitive) filter
    string will be returned.

    Each element of the returned list is a tuple: (scenario_id, scenario_name)
    """
    if name_filter:
        pattern = f"%{name_filter.lower()}%"
        q = """
            SELECT scenario_id, name
            FROM sensitivity_scenarios
            WHERE fiscal_year = ? AND LOWER(name) LIKE ?
        """
        params = (fiscal_year, pattern)
    else:
        q = "SELECT scenario_id, name FROM sensitivity_scenarios WHERE fiscal_year = ?;"
        params = (fiscal_year,)

    with _get_connection() as con:
        cur = con.cursor()
        cur.execute(q, params)
        rows = cur.fetchall()
    return [(int(sid), n) for sid, n in rows]


def get_sensitivity_impact(scenario_id: int, unit: str) -> float:
    """
    Obtain the numerical *impact* (in millions USD) associated with a sensitivity
    scenario for a particular *unit* (e.g. "1 cent/gal").
    """
    q = """
        SELECT impact_musd
        FROM sensitivity_impacts
        WHERE scenario_id = ? AND unit = ?
    """
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute(q, (scenario_id, unit))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No impact found for scenario_id={scenario_id} & unit={unit!r}")
    return float(row[0])


def get_one_cent_price_increase_impact(fiscal_year: int) -> float:
    """
    Convenience wrapper that directly returns the impact (M USD) for a *one-cent
    per gallon* jet-fuel price increase for the specified year.
    Internally, it first locates a scenario whose name includes "fuel price
    increase" (case-insensitive) and then extracts the impact for the
    '1 cent/gal' unit.
    """
    # Step-1: fetch candidate scenarios and pick one mentioning fuel price increase
    candidates = list_sensitivity_scenarios(fiscal_year, name_filter="fuel price increase")
    if not candidates:
        raise ValueError(f"No fuel-price sensitivity scenario found for year {fiscal_year}.")
    # In case multiple, choose the first deterministically (data crafted so there is exactly one)
    scenario_id, _ = candidates[0]
    # Step-2: pull the impact for the desired unit
    return get_sensitivity_impact(scenario_id, "1 cent/gal")

###############################################################################
# Public – arithmetic helpers                                                #
###############################################################################

def calculate_percentage(part: float, whole: float, precision: int = 2) -> float:
    """Return *part / whole × 100* with optional rounding precision."""
    if whole == 0:
        raise ZeroDivisionError("'whole' argument is zero while computing percentage.")
    return round((part / whole) * 100.0, precision)

###############################################################################
# Distractor / bonus tools                                                   #
###############################################################################

def list_all_divisions() -> List[str]:
    """Return the names of every business division in the company."""
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute("SELECT name FROM divisions ORDER BY name;")
        rows = cur.fetchall()
    return [n for (n,) in rows]


def get_total_expense_across_divisions(year: int, component: str) -> float:
    """
    Aggregate an expense component across *all* divisions for a given year.
    Mainly provided as a distractor; not needed for the target answer.
    """
    q = """
        SELECT SUM(amount_musd)
        FROM expenses
        WHERE fiscal_year = ? AND LOWER(component) = LOWER(?)
    """
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute(q, (year, component))
        row = cur.fetchone()
    return float(row[0] or 0.0)
