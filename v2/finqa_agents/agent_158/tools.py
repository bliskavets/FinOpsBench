import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default location used by the generator


def _fetch_single_value(query: str, params: tuple):
    """Internal helper that executes a SELECT returning a single numeric value."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data found for the specified parameters: %s" % (params,))
        return row[0]


def get_assets(entity_name: str, as_of_date: str) -> float:
    """
    Return the total assets (in millions) for the specified legal entity at the given date.
    Arguments:
        entity_name: Exact name of the entity, e.g. "Juniperus".
        as_of_date:  Date in ISO format YYYY-MM-DD, e.g. "2008-12-31".
    """
    query = (
        "SELECT assets_million FROM entity_financials "
        "WHERE entity_name = ? AND statement_date = ?"
    )
    return _fetch_single_value(query, (entity_name, as_of_date))


def get_liabilities(entity_name: str, as_of_date: str) -> float:
    """
    Return the total liabilities (in millions) for the specified legal entity at the given date.
    Arguments:
        entity_name: Exact name of the entity, e.g. "JCHL".
        as_of_date:  Date in ISO format YYYY-MM-DD, e.g. "2008-12-31".
    """
    query = (
        "SELECT liabilities_million FROM entity_financials "
        "WHERE entity_name = ? AND statement_date = ?"
    )
    return _fetch_single_value(query, (entity_name, as_of_date))


def compute_debt_to_asset_ratio(total_liabilities: float, total_assets: float, precision: int = 2) -> float:
    """
    Compute a debt-to-asset ratio given aggregate liabilities and assets figures.
    The result is rounded to the requested number of decimal places (default 2).
    """
    if total_assets == 0:
        raise ZeroDivisionError("Cannot divide by zero assets value.")
    ratio = total_liabilities / total_assets
    return round(ratio, precision)
