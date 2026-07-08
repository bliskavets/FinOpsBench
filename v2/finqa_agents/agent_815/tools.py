import sqlite3
from pathlib import Path

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###########################################################################
# Internal helpers (not exposed as tools for the agent)                  #
###########################################################################

def _get_connection():
    """Return a read‐only connection to the synthetic finance database."""
    # use URI mode so that we can open read-only; if the file does not exist
    # the caller will get an error that can be propagated up.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


def _query_single_value(sql: str, params: tuple) -> float:
    """Run a SQL query that must return exactly one row with one column."""
    with _get_connection() as conn:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query")
        return float(row[0])

###########################################################################
# Public tools available to the agent                                    #
###########################################################################

def get_net_revenue(year: int) -> float:
    """Return the company’s net revenue (in millions) for the specified year.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g., 2009 or 2010).

    Returns
    -------
    float
        The net revenue amount in millions of dollars.
    """
    metric_key = f"{year}_net_revenue"
    return _query_single_value(
        "SELECT amount FROM net_revenue_analysis WHERE metric = ?;", (metric_key,)
    )


def get_retail_electric_price_variance() -> float:
    """Return the variance (in millions) attributed exclusively to retail electric price changes when comparing 2010 versus 2009."""
    return _query_single_value(
        "SELECT amount FROM net_revenue_analysis WHERE metric = ?;",
        ("retail_electric_price_variance",),
    )

###########################################################################
# Optional helper tool (could be useful but not strictly necessary)       #
###########################################################################

def list_available_metrics() -> list:
    """Return a list of all metric names present in the analysis table.

    This tool can help the agent understand what data points exist.
    """
    with _get_connection() as conn:
        cur = conn.execute("SELECT metric FROM net_revenue_analysis;")
        return [row[0] for row in cur.fetchall()]