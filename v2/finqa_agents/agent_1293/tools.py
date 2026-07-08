import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"


def fetch_weighted_average_useful_life(category: str) -> float:
    """Return the weighted-average useful life (in years) for a given intangible-asset category.

    Parameters
    ----------
    category : str
        The intangible-asset category whose weighted-average useful life you need.

    Returns
    -------
    float
        The weighted-average useful life in years.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT weighted_average_useful_life FROM intangible_assets WHERE lower(category)=lower(?);",
        (category,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Category '{category}' not found in database")
    return float(row[0])


def compute_average(numbers: List[float]) -> float:
    """Compute the arithmetic average of a list of numeric values.

    This helper allows an agent to offload the calculation step instead of doing
    it internally.
    """
    if not numbers:
        raise ValueError("Received an empty list – cannot compute average")
    return sum(numbers) / len(numbers)
