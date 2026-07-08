import sqlite3
from functools import lru_cache

# -----------------------------------------------------------------------------
# Tools for the agent
# -----------------------------------------------------------------------------
# The tools below are the ONLY interface the agent will have to the underlying
# data.  They deliberately expose information in several small hops so that the
# agent has to combine calls to reach the final answer.
# -----------------------------------------------------------------------------

DEFAULT_DB_PATH = "synthetic_finance.db"


@lru_cache(maxsize=None)
def _get_conn(db_path: str = DEFAULT_DB_PATH):
    """Return a cached SQLite connection to the synthetic finance DB."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


# -----------------------------------------------------------------------------
# Basic lookup tools
# -----------------------------------------------------------------------------

def list_tracked_entities():
    """Return a list of all entities that have cumulative-return figures."""
    conn = _get_conn()
    rows = conn.execute("SELECT DISTINCT entity FROM cumulative_returns").fetchall()
    return [row[0] for row in rows]


def get_cumulative_value(entity: str, report_date: str):
    """Return the cumulative-return dollar value for a single entity on a given date.

    Parameters
    ----------
    entity : str
        Name of the entity (case-insensitive).
    report_date : str
        Fiscal year-end date in ISO format YYYY-MM-DD (e.g. "2012-12-31").
    """
    conn = _get_conn()
    row = conn.execute(
        """SELECT value FROM cumulative_returns
               WHERE lower(entity)=lower(?) AND report_date=?""",
        (entity, report_date),
    ).fetchone()
    if row is None:
        raise ValueError(f"No value found for entity '{entity}' on '{report_date}'.")
    return row[0]


# -----------------------------------------------------------------------------
# Convenience math helper tools (these intentionally require the agent to do
# multiple calls for multi-hop reasoning).
# -----------------------------------------------------------------------------

def percentage_change(initial_value: float, final_value: float):
    """Return the percentage change from initial_value to final_value rounded
    to the nearest whole number.  The sign is preserved (positive or negative).
    """
    if initial_value == 0:
        raise ValueError("Initial value cannot be zero when computing returns.")
    return round((final_value - initial_value) / initial_value * 100)


def difference_between_returns(return_a: float, return_b: float):
    """Return the arithmetic difference between two percentage returns.

    Example: if return_a = 30 and return_b = 39 this function returns -9.
    """
    return return_a - return_b