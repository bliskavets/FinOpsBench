import sqlite3
from pathlib import Path
from typing import List, Optional

# -----------------------------------------------------------------------------
# Path to the SQLite database produced by ``synthetic_db_generator_augmented.py``
# -----------------------------------------------------------------------------
DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

###############################################################################
# Internal DB helpers (NOT exposed as tools)                                   #
###############################################################################

def _run_query(query: str, params: tuple = ()) -> List[tuple]:
    """Execute *query* with *params* and return all fetched rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()


def _fetch_single_value(query: str, params: tuple = ()) -> Optional[float]:
    """Return the first column of the first row or ``None`` if absent."""
    rows = _run_query(query, params)
    return rows[0][0] if rows else None

###############################################################################
# Public TOOL functions                                                       #
###############################################################################

# NOTE: Each function below is intended to be exposed to an autonomous agent
# via the smol-agents framework.  Keep signatures & doc-strings crystal clear.


def list_statement_types(year: int) -> List[str]:
    """
    Return a list of *statement_type* strings that exist for the given *year*.
    Example: ["reorganization_items", "interest_expense", ...]
    """
    rows = _run_query(
        "SELECT DISTINCT statement_type FROM summary_totals WHERE year = ?",
        (year,),
    )
    return [r[0] for r in rows]


def list_reorganization_components(year: int) -> List[str]:
    """
    List all component names that appear in the *reorganization_items* statement
    for the specified *year*.
    """
    rows = _run_query(
        """
        SELECT c.component_name
        FROM financials f
        JOIN components c ON c.component_id = f.component_id
        WHERE f.year = ? AND f.statement_type = 'reorganization_items'
        ORDER BY c.component_name
        """,
        (year,),
    )
    return [r[0] for r in rows]


def get_component_amount_millions(year: int, statement_type: str, component_keyword: str) -> Optional[float]:
    """
    Retrieve the *amount_millions* for a component within the given
    *statement_type* and *year*.

    The *component_keyword* is matched case-insensitively as a substring of the
    stored component name.  Returns **None** if the component is not found.
    """
    return _fetch_single_value(
        """
        SELECT amount_millions
        FROM financials f
        JOIN components c ON c.component_id = f.component_id
        WHERE f.year = ?
          AND f.statement_type = ?
          AND LOWER(c.component_name) LIKE '%' || LOWER(?) || '%'
        LIMIT 1
        """,
        (year, statement_type, component_keyword),
    )


def get_reorganization_total_millions(year: int) -> Optional[float]:
    """
    Return the *total_millions* recorded for the *reorganization_items* statement
    in the specified *year*.
    """
    return _fetch_single_value(
        "SELECT total_millions FROM summary_totals WHERE year = ? AND statement_type = 'reorganization_items'",
        (year,),
    )

# -----------------------------------------------------------------------------
# Additional (potentially distracting) helper tools                            #
# -----------------------------------------------------------------------------

def get_interest_expense_total_millions(year: int) -> Optional[float]:
    """
    Return the *total_millions* for the *interest_expense* statement in *year*.
    This tool is **not necessary** for the target question but may appear useful
    to less careful agents.
    """
    return _fetch_single_value(
        "SELECT total_millions FROM summary_totals WHERE year = ? AND statement_type = 'interest_expense'",
        (year,),
    )