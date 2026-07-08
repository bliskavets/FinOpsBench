import sqlite3
from typing import List, Dict, Tuple

DB_PATH = "synthetic_finance.db"  # Default location where the DB generator stores the file


def _fetch_one(query: str, params: Tuple) -> Tuple:
    """Internal helper to execute a SELECT that must return a single row."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    return row


def list_entities() -> List[str]:
    """
    Return a list of all entities (stocks or indices) that have cumulative return
    data in the synthetic database.
    """
    query = "SELECT DISTINCT entity FROM cumulative_returns ORDER BY entity;"
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query)
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_available_years(entity: str) -> List[int]:
    """
    Given an entity, return the list of years for which we have recorded
    cumulative total return values.
    """
    query = (
        "SELECT year FROM cumulative_returns WHERE entity = ? ORDER BY year;"
    )
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, (entity,))
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_cumulative_return(entity: str, year: int) -> float:
    """
    Retrieve the cumulative total return (in dollars) for the specified entity and
    year. An exception is raised if the pair is not found.
    """
    row = _fetch_one(
        "SELECT return_value FROM cumulative_returns WHERE entity = ? AND year = ?;",
        (entity, year),
    )
    if row is None:
        raise ValueError(f"No cumulative return found for {entity} in {year}.")
    return float(row[0])


def compare_entities_by_year(entity_a: str, entity_b: str, year: int) -> str:
    """
    Compare the cumulative returns of two entities for a given year.
    Returns:
        "greater"  – if entity_a > entity_b
        "equal"    – if entity_a == entity_b
        "less"     – if entity_a < entity_b
    """
    val_a = get_cumulative_return(entity_a, year)
    val_b = get_cumulative_return(entity_b, year)
    if val_a > val_b:
        return "greater"
    if val_a < val_b:
        return "less"
    return "equal"