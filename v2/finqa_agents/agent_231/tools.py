import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper for internal use (not exposed as a tool)
# ---------------------------------------------------------------------------

def _query_single_value(query: str, params: tuple):
    """Run a SELECT that is expected to return exactly one row and one column."""
    conn = sqlite3.connect(DB_PATH.as_posix())
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Query returned no result for parameters %s" % str(params))
    return row[0]

# ---------------------------------------------------------------------------
# Tools exposed to the agent
# ---------------------------------------------------------------------------

def get_sales_billion_usd(category: str, year: int) -> float:
    """
    Return the sales figure (in billions of USD) for a given product category and
    calendar year.

    Parameters
    ----------
    category : str
        The exact name of the product category as stored in the database, e.g.
        "printing papers and graphic arts supplies and equipment".
    year : int
        Four-digit year.

    Returns
    -------
    float
        Sales expressed in billions of US dollars.  For example, 4.1 means
        4.1 billion USD.
    """
    query = """
        SELECT sales_billion_usd
          FROM product_sales
         WHERE product_category = ? AND year = ?
    """
    return float(_query_single_value(query, (category, year)))


def calculate_percent_decrease(previous_value: float, current_value: float) -> str:
    """
    Compute the percentage decrease from *previous_value* to *current_value*.

    The result is rounded to the nearest whole percentage point and returned as
    a percentage string, e.g. "21%".
    """
    if previous_value == 0:
        raise ZeroDivisionError("Previous value cannot be zero when computing a percentage change.")
    pct = round((previous_value - current_value) / previous_value * 100)
    return f"{pct}%"

# ---------------------------------------------------------------------------
# A supplementary tool that is **not** required for the optimal plan but may
# entice less-robust agents.
# ---------------------------------------------------------------------------

def list_all_product_categories() -> list:
    """
    Return a list of all distinct product categories stored in the database.
    This tool is optional for solving the current task but can help agents to
    discover available categories programmatically.
    """
    conn = sqlite3.connect(DB_PATH.as_posix())
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT product_category FROM product_sales")
    categories = [row[0] for row in cur.fetchall()]
    conn.close()
    return categories
