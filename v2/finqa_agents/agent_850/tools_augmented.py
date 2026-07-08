import os
import sqlite3
from typing import List, Tuple, Union, Dict

"""
Augmented tool-layer that exposes *high-level* helper functions for agents.
The underlying storage is the SQLite database produced by
`synthetic_db_generator_augmented.py` which implements a richer schema with
separate tables for aliases, regulations and yearly financial impacts.

The tools are intentionally granular so that an agent must chain a few calls
(alias → id → impacts → arithmetic) to arrive at the final answer.  Several
extra helper tools – not strictly necessary – are also provided to increase
branching factor (and therefore difficulty).
"""

# ---------------------------------------------------------------------------
# Configuration – how to locate the SQLite database file
# ---------------------------------------------------------------------------
DEFAULT_DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helper – _execute_query (NOT exported as a tool)
# ---------------------------------------------------------------------------

def _execute_query(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a SELECT on the finance DB and return all rows."""
    conn = sqlite3.connect(DEFAULT_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Tool 1 – resolve alias → regulation_id
# ---------------------------------------------------------------------------

def resolve_regulation_alias(alias: str) -> int:
    """
    Given *alias* (e.g. "Dodd-Frank" or "SOX"), return the internal integer
    `regulation_id` used in the database.

    Raises
    ------
    ValueError if the alias is unknown.
    """
    rows = _execute_query(
        """
        SELECT regulation_id
        FROM regulation_aliases
        WHERE LOWER(alias) = LOWER(?)
        """,
        (alias,),
    )
    if not rows:
        raise ValueError(f"Unknown regulation alias: {alias}")
    # alias is the PK so at most one row
    return int(rows[0][0])


# ---------------------------------------------------------------------------
# Tool 2 – retrieve yearly impacts for a regulation_id, optionally filtered
# ---------------------------------------------------------------------------

def get_regulation_impacts(
    regulation_id: int,
    impact_type: str = "negative",
) -> List[Tuple[int, int]]:
    """
    Return a list of tuples ``(year, amount_millions)`` for *regulation_id*.

    Parameters
    ----------
    regulation_id : int
        The internal identifier from the `regulations` table.
    impact_type : str, optional
        Either "negative" or "positive".  Defaults to "negative" because the
        question we care about is about negative revenue impacts.
    """
    rows = _execute_query(
        """
        SELECT fiscal_year, amount_millions
        FROM financial_impacts
        WHERE regulation_id = ? AND impact_type = ?
        ORDER BY fiscal_year;
        """,
        (regulation_id, impact_type),
    )
    return [(int(year), int(amount)) for year, amount in rows]


# ---------------------------------------------------------------------------
# Tool 3 – pick impact amount for a specific year from a list of (year, amount)
# ---------------------------------------------------------------------------

def pick_years(
    impacts: List[Tuple[int, int]],
    years: List[int],
) -> List[int]:
    """
    Given *impacts* as returned by `get_regulation_impacts`, keep only the
    entries whose year is in *years* and return their *amount* component.
    """
    targets = set(years)
    return [amount for (yr, amount) in impacts if yr in targets]


# ---------------------------------------------------------------------------
# Tool 4 – arithmetic helper (same as non-augmented version for convenience)
# ---------------------------------------------------------------------------

def sum_millions(values: List[Union[int, float]]) -> float:
    """Return the arithmetic sum of the inputs (can mix int/float)."""
    return float(sum(values))


# ---------------------------------------------------------------------------
# Supplementary (distractor) tools – *not* needed for the correct plan
# ---------------------------------------------------------------------------

def list_regulations_by_category(category: str) -> List[Dict[str, Union[int, str]]]:
    """Return all regulations that belong to *category* (e.g. "Capital")."""
    rows = _execute_query(
        """
        SELECT id, formal_name, enactment_year
        FROM regulations
        WHERE LOWER(category) = LOWER(?)
        ORDER BY enactment_year;
        """,
        (category,),
    )
    return [
        {"regulation_id": int(rid), "formal_name": name, "enactment_year": int(yr)}
        for rid, name, yr in rows
    ]


def get_total_positive_impact(regulation_id: int) -> int:
    """Return the sum of *positive* impacts for the given regulation."""
    rows = _execute_query(
        """
        SELECT SUM(amount_millions)
        FROM financial_impacts
        WHERE regulation_id = ? AND impact_type = 'positive';
        """,
        (regulation_id,),
    )
    return int(rows[0][0] or 0)
