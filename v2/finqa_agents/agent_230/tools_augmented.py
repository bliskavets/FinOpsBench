import sqlite3
from typing import List, Dict, Optional, Tuple

"""
Augmented Tools wrapping the *augmented* synthetic_finance.db.
These tools deliberately expose functionality in small, composable chunks so
that an agent must perform multiple steps (and potentially multiple tool
invocations) to obtain the final answer.

The functions prefixed with get_* are intended to be called by an LLM-based
agent through a Tool abstraction (e.g. smol-agents, LangChain, etc.).  Each
function includes a concise docstring that should be surfaced to the agent so
it understands the capability without revealing the underlying database
schema.

NOTE:  The tools do *not* allow arbitrary SQL execution.  They are thin,
use-case-oriented helpers that collectively provide enough power to navigate
from the high-level scenario description to the specific numeric answer while
also introducing several distraction paths.
"""

DB_PATH: str = "synthetic_finance.db"  # All tools default to this location

#######################################################################
# Helper (internal)                                                   #
#######################################################################

def _connect(db_path: str = DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

#######################################################################
# Public tool functions                                               #
#######################################################################

def list_oci_components(db_path: str = DB_PATH) -> List[str]:
    """Return a list of all OCI (Other Comprehensive Income) component names.

    Example return value:
        [
            "cumulative_foreign_currency_translation",
            "unrealized_losses_available_for_sale_securities",
            ...
        ]
    """
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT name FROM oci_components ORDER BY name ASC;")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def describe_oci_component(component_name: str, db_path: str = DB_PATH) -> Optional[str]:
    """Return the textual description for a given OCI component name.

    If the component does not exist, the function returns None.
    """
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT description FROM oci_components WHERE name = ?;", (component_name,))
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


def get_years_with_amounts(component_name: str, db_path: str = DB_PATH) -> List[int]:
    """Return a sorted list of fiscal years for which *component_name* has recorded amounts."""
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT fy.year
        FROM oci_amounts oa
        JOIN oci_components oc  ON oc.component_id = oa.component_id
        JOIN fiscal_years fy    ON fy.year_id      = oa.year_id
        WHERE oc.name = ?
        ORDER BY fy.year ASC;
        """,
        (component_name,),
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_amount_for_component_year(component_name: str, year: int, db_path: str = DB_PATH) -> Optional[int]:
    """Return the OCI amount (in millions) for *component_name* in *year*.

    Returns None if the specific combination does not exist.
    """
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT oa.amount_millions
        FROM oci_amounts oa
        JOIN oci_components oc  ON oc.component_id = oa.component_id
        JOIN fiscal_years fy    ON fy.year_id      = oa.year_id
        WHERE oc.name = ? AND fy.year = ?;
        """,
        (component_name, year),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


def get_all_amounts_for_component(component_name: str, db_path: str = DB_PATH) -> Dict[int, int]:
    """Return a mapping {year: amount_in_millions} for the specified component."""
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT fy.year, oa.amount_millions
        FROM oci_amounts oa
        JOIN oci_components oc  ON oc.component_id = oa.component_id
        JOIN fiscal_years fy    ON fy.year_id      = oa.year_id
        WHERE oc.name = ?;
        """,
        (component_name,),
    )
    data = {row[0]: row[1] for row in cur.fetchall()}
    conn.close()
    return data


def get_max_amount_for_component(component_name: str, db_path: str = DB_PATH) -> Optional[Tuple[int, int]]:
    """Return a tuple (max_amount, year) for the given component.

    If the component has no data, returns None.
    """
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT MAX(oa.amount_millions), fy.year
        FROM oci_amounts oa
        JOIN oci_components oc  ON oc.component_id = oa.component_id
        JOIN fiscal_years fy    ON fy.year_id      = oa.year_id
        WHERE oc.name = ?;
        """,
        (component_name,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None or row[0] is None:
        return None
    return row[0], row[1]

# ------------------------------------------------------------------ #
# Distractor / supplementary tools (not needed for the correct plan) #
# ------------------------------------------------------------------ #

def get_global_max_amount(db_path: str = DB_PATH) -> Tuple[str, int, int]:
    """Return (component_name, amount, year) representing the single *largest* OCI amount in the entire database.

    WARNING: This can yield a component unrelated to the question at hand.
    """
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT oc.name, oa.amount_millions, fy.year
        FROM oci_amounts oa
        JOIN oci_components oc ON oc.component_id = oa.component_id
        JOIN fiscal_years fy   ON fy.year_id      = oa.year_id
        ORDER BY oa.amount_millions DESC
        LIMIT 1;
        """,
    )
    row = cur.fetchone()
    conn.close()
    return row  # could be None if db empty


def get_average_amount_for_component(component_name: str, db_path: str = DB_PATH) -> Optional[float]:
    """Return the arithmetic average of amounts recorded for *component_name*.

    Not required for solving the main task; included for extra reasoning branches.
    """
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT AVG(oa.amount_millions)
        FROM oci_amounts oa
        JOIN oci_components oc ON oc.component_id = oa.component_id
        WHERE oc.name = ?;
        """,
        (component_name,),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


__all__ = [
    # Core discovery helpers
    "list_oci_components",
    "describe_oci_component",
    "get_years_with_amounts",
    "get_amount_for_component_year",
    "get_all_amounts_for_component",
    "get_max_amount_for_component",
    # Supplementary / distractors
    "get_global_max_amount",
    "get_average_amount_for_component",
]