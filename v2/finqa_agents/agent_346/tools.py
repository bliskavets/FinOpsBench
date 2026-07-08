import sqlite3
from pathlib import Path

DB_PATH = Path("synthetic_finance.db")  # default location created by synthetic_db_generator

#############################
# Low-level DB access helpers
#############################

def _fetch_one(query: str, params=()):
    """Internal helper to run a SELECT that must return exactly one row with one column."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"The database file {DB_PATH} was not found. Run synthetic_db_generator.py first."
        )
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query: %s" % query)
        return row[0]

#############################
# Public tools the agent sees
#############################

def get_gross_unpaid_loss_reserve(year: int) -> float:
    """Return gross unpaid loss & loss expense reserve for the given year in billions of USD."""
    return _fetch_one(
        "SELECT gross_billion FROM reserve_summary WHERE year = ?", (year,)
    )


def get_net_unpaid_loss_reserve(year: int) -> float:
    """Return net unpaid loss & loss expense reserve for the given year in billions of USD."""
    return _fetch_one(
        "SELECT net_billion FROM reserve_summary WHERE year = ?", (year,)
    )


def get_net_losses_incurred(year: int) -> float:
    """Return net losses and loss expenses incurred for the given year in millions of USD."""
    return _fetch_one(
        "SELECT net_million FROM loss_expense_incurred WHERE year = ?", (year,)
    )


# --- Simple arithmetic helpers to enforce multi-hop reasoning ---

def convert_millions_to_billions(amount_in_millions: float) -> float:
    """Convert a monetary amount from millions to billions of USD."""
    return amount_in_millions / 1000.0


def add_numbers(a: float, b: float) -> float:
    """Return the sum of two numbers."""
    return a + b


def divide_numbers(numerator: float, denominator: float) -> float:
    """Divide numerator by denominator and return the result.
    Raises ValueError if denominator is 0.
    """
    if denominator == 0:
        raise ValueError("Denominator cannot be zero.")
    return numerator / denominator


def multiply_by_100(value: float) -> float:
    """Multiply the given value by 100. Useful for converting a fraction to a percentage value."""
    return value * 100


__all__ = [
    "get_gross_unpaid_loss_reserve",
    "get_net_unpaid_loss_reserve",
    "get_net_losses_incurred",
    "convert_millions_to_billions",
    "add_numbers",
    "divide_numbers",
    "multiply_by_100",
]