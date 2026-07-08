import sqlite3
from typing import List, Optional, Dict
from pathlib import Path

"""
A lightweight toolbox that exposes **abstracted** access to the synthetic_finance.db
SQLite database created by *synthetic_db_generator.py*.

The design goal is to give an agent only the high-level business concepts it needs
(investment names, proceeds, gains) while keeping the low-level SQL details
hidden.  The tools purposely return *atomic* pieces of information so that an
agent has to combine several of them (multi-hop reasoning) in order to arrive at
the final answer.
"""

###############################################################################
# Internal helpers – NOT exposed as tools
###############################################################################

def _open_connection(db_path: str = "synthetic_finance.db") -> sqlite3.Connection:
    """Open a read-only connection to the SQLite DB.

    Using URI mode with `mode=ro` so that the database cannot be modified via
    the tool layer.
    """
    uri = f"file:{Path(db_path).as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Utility wrapper that executes *query* expecting a single FLOAT result."""
    with _open_connection() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else float(row[0])

###############################################################################
# Exposed tools
###############################################################################

def list_all_investments() -> List[str]:
    """Return the list of distinct investment names available in the DB.

    Example usage:
        >>> list_all_investments()
        ['Clearwire transactions', 'Acquisition of ABC Corp', ...]
    """
    query = "SELECT DISTINCT investment_name FROM investment_transactions ORDER BY investment_name"
    with _open_connection() as conn:
        cur = conn.execute(query)
        return [row[0] for row in cur.fetchall()]


def get_investment_proceeds(investment_name: str, fiscal_year: int) -> Optional[float]:
    """Return *proceeds* (in millions) for the specified investment and year.

    If the (investment_name, fiscal_year) pair does not exist, **None** is
    returned.
    """
    query = (
        "SELECT proceeds_million FROM investment_transactions "
        "WHERE investment_name = ? AND fiscal_year = ? LIMIT 1"
    )
    return _fetch_single_value(query, (investment_name, fiscal_year))


def get_investment_gain(investment_name: str, fiscal_year: int) -> Optional[float]:
    """Return *gain* (in millions) for the specified investment and year.

    If the (investment_name, fiscal_year) pair does not exist, **None** is
    returned.
    """
    query = (
        "SELECT gain_million FROM investment_transactions "
        "WHERE investment_name = ? AND fiscal_year = ? LIMIT 1"
    )
    return _fetch_single_value(query, (investment_name, fiscal_year))


def calculate_percentage(numerator: float, denominator: float, decimals: int = 1) -> Optional[str]:
    """Utility math tool to express *numerator/denominator* as a percentage string.

    Returns a formatted percentage such as '93.4%'.  If *denominator* is zero,
    returns **None** to signal an invalid operation.
    """
    if denominator == 0:
        return None
    percent = (numerator / denominator) * 100.0
    format_str = f"{{:.{decimals}f}}%"
    return format_str.format(percent)
