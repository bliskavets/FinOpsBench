import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py


def _fetch_single_value(query: str, params: tuple = ()) -> float:
    """Internal helper to execute *query* and return the first column of the first row as a float."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Query returned no rows: " + query)
    return float(row[0])


def _fetch_single_row(query: str, params: tuple = ()) -> Dict[str, float]:
    """Return an entire row from the contractual_obligations table as a dict."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    if row is None:
        conn.close()
        raise ValueError("Row not found for parameters " + str(params))

    # Get column names to build dict
    col_names = [desc[0] for desc in cur.description]
    result = dict(zip(col_names, row))
    conn.close()
    return result


# ---------------------------------------------------------------------------
# Public Tools (exposed to the agent)
# ---------------------------------------------------------------------------

def list_contractual_categories() -> List[str]:
    """Return a list of all contractual obligation categories that are tracked.

    Example return value: [
        'long-term debt (including interest)',
        'operating leases',
        'purchase obligations',
        'total'
    ]"""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT category FROM contractual_obligations")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_category_total_amount(category: str) -> float:
    """Return the *total* dollar amount (in millions) associated with the specified category.

    Parameters
    ----------
    category : str
        Name of the contractual obligation line item (case-insensitive match).

    Returns
    -------
    float
        Dollar value in millions. Example: 5342.0 for 'long-term debt (including interest)'.
    """
    return _fetch_single_value(
        "SELECT amount_due_total_mil FROM contractual_obligations WHERE LOWER(category)=LOWER(?)",
        (category,),
    )


def get_overall_contractual_obligations_total() -> float:
    """Return the grand total of all contractual obligations (in millions).

    This is the amount listed under the 'total' row of the obligations table."""
    return get_category_total_amount("total")
