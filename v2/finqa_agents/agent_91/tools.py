import sqlite3
from pathlib import Path

DB_PATH = Path("synthetic_finance.db")

###############################
# Helper – internal use only #
###############################

def _fetch_single_value(query: str, params: tuple):
    """Internal helper that opens the database, executes *query* with *params* and
    returns the first column of the first row. Raises ValueError when nothing
    is found.
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "Synthetic finance database not found. Run synthetic_db_generator.py first."  # noqa: E501
        )

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Requested value not found in the synthetic database.")
        return row[0]

############################################
# Public tools available to the LLM agent  #
############################################

def get_authorized_share_count(stock_type: str) -> int:
    """Return the number of shares the company is authorised to issue for the
    provided *stock_type* (e.g., "common", "preferred").
    Example:
        >>> get_authorized_share_count("common")
        525000000
    """
    query = "SELECT authorized_shares FROM stock_authorization WHERE stock_type = ?;"
    value = _fetch_single_value(query, (stock_type.lower(),))
    return int(value)


def get_par_value_per_share(stock_type: str) -> float:
    """Return the par value (in dollars) attached to each authorised share of the
    requested *stock_type* (e.g., "common").  If the stock has no par value,
    the function returns None.
    Example:
        >>> get_par_value_per_share("common")
        0.25
    """
    query = "SELECT par_value FROM stock_authorization WHERE stock_type = ?;"
    value = _fetch_single_value(query, (stock_type.lower(),))
    # SQLite returns None as-is; cast only when not None
    return float(value) if value is not None else None


def compute_total_par_value(authorized_shares: int, par_value: float) -> int:
    """Compute and return the total par value (in dollars) that would be recorded
    in shareholders' equity *if all authorised shares were issued and
    outstanding*.

    Arguments
    ---------
    authorized_shares: int
        Total number of authorised shares.
    par_value: float
        Par value per share in dollars.  If *par_value* is None, the function
        raises a ValueError because the computation would be undefined.
    """
    if par_value is None:
        raise ValueError("Cannot compute total par value for stock without par value.")

    total = authorized_shares * par_value
    # Par value usually stated to nearest cent but here integer is expected
    return int(round(total))
