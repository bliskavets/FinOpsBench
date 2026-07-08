import sqlite3
from typing import List, Union, Iterable
from pathlib import Path

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

############################
# Low-level DB util
############################

def _fetch_one(query: str, params: Iterable[Union[str, int, float]] = ()):
    """Internal helper to fetch a single row/column from the SQLite DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    cur.close()
    conn.close()
    return row

############################
# Public tools
############################

def get_amount_by_description(description: str) -> float:
    """Return the numeric amount (in millions) for the exact description provided."""
    row = _fetch_one(
        "SELECT amount FROM notes_summary WHERE LOWER(description)=LOWER(?) LIMIT 1;",
        (description,)
    )
    if row is None:
        raise ValueError(f"Description '{description}' not found in database.")
    return float(row[0])


def get_all_descriptions_containing(keyword: str) -> List[str]:
    """Return every description that contains the given keyword (case-insensitive)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT description FROM notes_summary WHERE LOWER(description) LIKE LOWER(?)",
        (f"%{keyword}%",),
    )
    results = [row[0] for row in cur.fetchall()]
    cur.close()
    conn.close()
    return results


def sum_amounts_for_descriptions(descriptions: List[str]) -> float:
    """Return the total amount (in millions) for a list of exact description strings."""
    total = 0.0
    for desc in descriptions:
        total += get_amount_by_description(desc)
    return total


def filter_descriptions_by_year(descriptions: List[str], years: List[int]) -> List[str]:
    """Filter provided descriptions keeping only those that mention any of the years supplied."""
    years_str = [str(y) for y in years]
    return [d for d in descriptions if any(y in d for y in years_str)]


def get_net_proceeds() -> float:
    """Convenience helper to fetch the 'net proceeds' amount."""
    return get_amount_by_description("net proceeds")


def calculate_percentage(part: float, whole: float, precision: int = 2) -> str:
    """Calculate (part / whole * 100) rounded to desired precision and return as string with % sign."""
    if whole == 0:
        raise ZeroDivisionError("Whole value cannot be zero while computing percentage.")
    return f"{round(part / whole * 100, precision)}%"


__all__ = [
    "get_amount_by_description",
    "get_all_descriptions_containing",
    "sum_amounts_for_descriptions",
    "filter_descriptions_by_year",
    "get_net_proceeds",
    "calculate_percentage",
]