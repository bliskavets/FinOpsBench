import sqlite3
from typing import Optional

# ---------------------------------------------------------------------------
# Internal DB helper
# ---------------------------------------------------------------------------

_DB_PATH = "synthetic_finance.db"  # Orchestrating code may monkey-patch this


def _run_query(sql: str, params: tuple) -> Optional[float]:
    """Execute a scalar SELECT query against the SQLite DB and return the value.

    Args:
        sql: SQL text containing a single positional placeholder for params.
        params: Tuple of parameters bound to the SQL statement.

    Returns
    -------
    Optional[float]
        The single value returned by the query, cast to ``float``. ``None`` if
        the query returns no rows.
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]

# ---------------------------------------------------------------------------
# Public tool functions – these will be exposed to the agent layer.
# ---------------------------------------------------------------------------

def get_cash_spent_on_buybacks(year: int) -> float:
    """Return cash (in *billions* USD) spent on share repurchases in *year*.

    This is purposely scoped so the agent does **not** need to know SQL or the
    underlying schema.
    """
    sql = "SELECT cash_spent_billion FROM share_repurchases WHERE year = ?;"
    value = _run_query(sql, (year,))
    if value is None:
        raise ValueError(f"No buy-back cash figure found for year {year}.")
    return float(value)


def get_number_of_shares_repurchased(year: int) -> float:
    """Return shares (in *millions*) repurchased in the specified *year*."""
    sql = "SELECT shares_bought_million FROM share_repurchases WHERE year = ?;"
    value = _run_query(sql, (year,))
    if value is None:
        raise ValueError(f"No share-count figure found for year {year}.")
    return float(value)
