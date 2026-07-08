import sqlite3
from typing import List, Tuple, Dict, Union

"""
Augmented toolset that sits on top of the *augmented* synthetic finance
SQLite database built by `synthetic_db_generator_augmented.py`.

Design goals:
1. Provide several atomic tools so an agent needs to combine them in
   multiple hops (e.g. fetch raw numbers → convert units → compute ratio).
2. Hide SQL details – the agent only sees meaningful financial actions.
3. Introduce a few extra, potentially misleading helpers so that the
   tool‐selection problem stays non-trivial.
"""

_DB_PATH: str = "synthetic_finance.db"  # default path produced by the generator

###############################################################################
# Low-level helpers (PRIVATE)                                                 #
###############################################################################

def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()


def _fetch_one(query: str, params: Tuple) -> Union[Tuple, None]:
    rows = _fetch_all(query, params)
    return rows[0] if rows else None

###############################################################################
# Public tool APIs                                                            #
###############################################################################

def list_derivative_types() -> List[str]:
    """Return all derivative categories present in the database, sorted A-Z."""
    rows = _fetch_all("SELECT name FROM derivative_types ORDER BY name;")
    return [r[0] for r in rows]


def find_derivative_types_containing(keyword: str) -> List[str]:
    """Case-insensitive search for derivative types containing `keyword`."""
    kw = f"%{keyword.lower()}%"
    rows = _fetch_all(
        "SELECT name FROM derivative_types WHERE LOWER(name) LIKE ? ORDER BY name;",
        (kw,),
    )
    return [r[0] for r in rows]


def list_years_for_derivative(derivative_type: str) -> List[int]:
    """Return an ordered list of fiscal years for which we have data for `derivative_type`."""
    rows = _fetch_all(
        """
        SELECT DISTINCT fiscal_year
        FROM notionals n
        JOIN derivative_types d ON d.id = n.derivative_type_id
        WHERE d.name = ?
        ORDER BY fiscal_year;
        """,
        (derivative_type,),
    )
    return [r[0] for r in rows]


def get_notional_record(year: int, derivative_type: str) -> Dict[str, Union[float, str]]:
    """Return the raw amount and its unit for the given derivative/year.

    Output example: {"amount": 1.29, "unit": "billion"}
    If no record exists, raises ValueError.
    """
    row = _fetch_one(
        """
        SELECT n.amount, n.unit
        FROM notionals n
        JOIN derivative_types d ON d.id = n.derivative_type_id
        WHERE d.name = ? AND n.fiscal_year = ?;
        """,
        (derivative_type, year),
    )
    if row is None:
        raise ValueError(f"No notional data for derivative '{derivative_type}' in year {year}.")
    return {"amount": float(row[0]), "unit": row[1]}


def convert_to_million(amount: float, unit: str) -> float:
    """Convert `amount` expressed in `unit` (million/billion) into millions."""
    unit_norm = unit.lower()
    if unit_norm == "million":
        return amount
    if unit_norm == "billion":
        return amount * 1000.0
    raise ValueError(f"Unsupported unit: {unit}")


def calculate_ratio(numerator: float, denominator: float, precision: int = 2) -> float:
    """Return the ratio rounded to the desired decimal `precision`."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – cannot compute ratio.")
    return round(numerator / denominator, precision)

###############################################################################
# Distractor / convenience helpers (not strictly needed to solve the task)   #
###############################################################################

def get_latest_year() -> int:
    """Return the most recent fiscal year that appears in the database."""
    row = _fetch_one("SELECT MAX(fiscal_year) FROM notionals;", ())
    return int(row[0]) if row and row[0] is not None else None


def average_notional_for_year(year: int) -> float:
    """Return the average notional (converted to millions) across *all* derivatives for `year`."""
    rows = _fetch_all(
        """
        SELECT amount, unit
        FROM notionals
        WHERE fiscal_year = ?;
        """,
        (year,),
    )
    if not rows:
        raise ValueError(f"No data for year {year}.")
    values_mn = [convert_to_million(a, u) for a, u in rows]
    return sum(values_mn) / len(values_mn)
