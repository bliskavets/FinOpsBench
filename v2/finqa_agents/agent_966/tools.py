import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _fetch_single_value(query: str, params: tuple) -> Union[float, None]:
    """Internal helper to run a SELECT that returns one numeric cell."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]


def get_net_income(year: int) -> float:
    """
    Return the consolidated net income (or loss) for the given fiscal year, in millions.
    Positive numbers indicate income, negative numbers indicate loss.
    """
    value = _fetch_single_value(
        "SELECT net_income FROM income_statement WHERE year = ?;", (year,)
    )
    if value is None:
        raise ValueError(f"No net income data for year {year}")
    return float(value)


def get_income_tax_expense(year: int) -> float:
    """
    Return the income tax expense (benefit) for the specified fiscal year, in millions.
    A negative figure represents a tax benefit.
    """
    value = _fetch_single_value(
        "SELECT income_tax_expense FROM income_statement WHERE year = ?;", (year,)
    )
    if value is None:
        raise ValueError(f"No tax expense data for year {year}")
    return float(value)


def get_pre_tax_income(year: int) -> float:
    """
    Return pretax income for the year, computed as:
        pretax = net_income + income_tax_expense
    This reverses the standard relationship: Net income = Pretax income – Tax expense.
    """
    net = get_net_income(year)
    tax = get_income_tax_expense(year)
    return net + tax


def calculate_ratio(numerator: float, denominator: float, percent: bool = False) -> float:
    """
    Generic helper: returns numerator / denominator.
    If percent=True, multiply by 100 to convert to percentage points.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero in ratio calculation")
    ratio = numerator / denominator
    return ratio * 100 if percent else ratio
