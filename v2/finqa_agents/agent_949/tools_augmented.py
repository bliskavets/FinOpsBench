import sqlite3
from typing import List, Dict

# ---------------------------------------------------------------------------
# Internal helpers – NOT exposed to the agent (no docstring on purpose)
# ---------------------------------------------------------------------------
DB_PATH = "synthetic_finance.db"

def _query_db(query: str, params: tuple = ()):
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
        return rows
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tools – every function below is part of the agent interface.
# ---------------------------------------------------------------------------

def list_numeric_year_labels_between(start_year: int, end_year: int) -> List[str]:
    """Return a sorted list of year labels (e.g., '2018') that are numeric and
    fall between *start_year* and *end_year* (inclusive). Non-numeric labels
    such as 'thereafter' or 'total' are excluded.
    """
    query = """
        SELECT y.year_label
        FROM years AS y
        WHERE y.is_numeric = 1 AND CAST(y.year_label AS INTEGER) BETWEEN ? AND ?
        ORDER BY CAST(y.year_label AS INTEGER)
    """
    rows = _query_db(query, (start_year, end_year))
    return [label for (label,) in rows]


def list_all_category_names() -> List[str]:
    """Return the list of all obligation category names present in the DB.
    This can help an agent discover available categories before drilling down
    into specific ones.
    """
    rows = _query_db("SELECT category_name FROM categories ORDER BY category_name")
    return [name for (name,) in rows]


def get_category_identifier(category_name: str) -> int:
    """Return an internal identifier integer for the provided *category_name*.
    The identifier can subsequently be used with other tools that require a
    *category_id* argument.
    """
    rows = _query_db(
        "SELECT category_id FROM categories WHERE category_name = ?", (category_name,)
    )
    if not rows:
        raise ValueError(f"Unknown category '{category_name}'")
    return rows[0][0]


def get_obligation_amount(year_label: str, category_id: int) -> int:
    """Return the amount (in millions) for the given *year_label* and
    *category_id*.  If no record exists, a ValueError is raised.
    """
    rows = _query_db(
        """
        SELECT o.amount_millions
        FROM obligations AS o
        JOIN years       AS y ON y.year_id = o.year_id
        WHERE y.year_label = ? AND o.category_id = ?
        """,
        (year_label, category_id),
    )
    if not rows:
        raise ValueError(
            f"No obligation data for year '{year_label}' and category_id {category_id}"
        )
    return rows[0][0]


def compute_range(values: List[int]) -> int:
    """Compute the mathematical range (max – min) for a list of integers."""
    if not values:
        raise ValueError("Cannot compute range of empty list")
    return max(values) - min(values)

# ---------------------------------------------------------------------------
# A couple of distraction / decoy tools (they do *not* hurt correctness but
# may mislead a less disciplined agent).
# ---------------------------------------------------------------------------

def get_all_obligations_for_year(year_label: str) -> Dict[str, int]:
    """Return a mapping {category_name: amount_in_millions} for *all* obligation
    categories stored for the specified *year_label*.
    Useful for broad overviews but may include lots of irrelevant data.
    """
    query = """
        SELECT c.category_name, o.amount_millions
        FROM obligations AS o
        JOIN years       AS y ON y.year_id = o.year_id
        JOIN categories  AS c ON c.category_id = o.category_id
        WHERE y.year_label = ?
    """
    rows = _query_db(query, (year_label,))
    if not rows:
        raise ValueError(f"No obligations recorded for year '{year_label}'")
    return {cat: amt for (cat, amt) in rows}


def average_obligation_between(year_label_start: str, year_label_end: str, category_id: int) -> float:
    """Return the average amount (in millions) for the given *category_id* across
    all numeric years between *year_label_start* and *year_label_end* (inclusive).
    Mainly provided as a potential distraction statistic.
    """
    query = """
        SELECT AVG(o.amount_millions)
        FROM obligations AS o
        JOIN years AS y ON y.year_id = o.year_id
        WHERE y.is_numeric = 1 
              AND CAST(y.year_label AS INTEGER) BETWEEN CAST(? AS INTEGER) AND CAST(? AS INTEGER)
              AND o.category_id = ?
    """
    rows = _query_db(query, (year_label_start, year_label_end, category_id))
    return float(rows[0][0]) if rows and rows[0][0] is not None else 0.0
