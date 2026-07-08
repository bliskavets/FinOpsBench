import sqlite3
from typing import List, Optional

# Default path for the SQLite database built by `synthetic_db_generator_augmented.py`
DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper-level catalogue utilities
# ---------------------------------------------------------------------------

def list_all_assumption_types(db_path: str = DB_PATH) -> List[str]:
    """Return a list of every assumption *name* registered in the catalogue.

    Examples
    --------
    >>> list_all_assumption_types()
    ['risk_free_rate', 'expected_life', 'volatility_company', ...]
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT name FROM assumption_types ORDER BY name")
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def get_type_id_by_name(name: str, db_path: str = DB_PATH) -> Optional[int]:
    """Resolve an *assumption type name* to its internal ``id`` key.

    Returns ``None`` if the name is not present in the catalogue.  When an ID
    is returned, it can be supplied to other tools such as
    :pyfunc:`get_assumption_value_for_year`.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT id FROM assumption_types WHERE name = ?", (name,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# ---------------------------------------------------------------------------
# Value-level retrieval utilities (require the numeric *type_id*)
# ---------------------------------------------------------------------------

def list_years_with_value(type_id: int, db_path: str = DB_PATH) -> List[int]:
    """Return ascending list of fiscal years for which *type_id* has a value."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT year FROM assumption_values
        WHERE type_id = ?
        ORDER BY year
        """,
        (type_id,),
    )
    years = [r[0] for r in cur.fetchall()]
    conn.close()
    return years


def get_assumption_value_for_year(type_id: int, year: int, db_path: str = DB_PATH) -> Optional[float]:
    """Retrieve the numeric *value* stored for (year, type_id).

    The raw numeric value is returned with **no unit conversion**.  For the
    *risk_free_rate* type, the value is a percentage such as ``4.23`` for
    *4.23 %*.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value FROM assumption_values
        WHERE type_id = ? AND year = ?
        """,
        (type_id, year),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# ---------------------------------------------------------------------------
# Convenience single-hop wrappers (these *internally* stitch helpers together)
# ---------------------------------------------------------------------------

def get_risk_free_rate(year: int, db_path: str = DB_PATH) -> Optional[float]:
    """Directly obtain the Black–Scholes *risk-free rate* (in %) for *year*.

    This wrapper uses :pyfunc:`get_type_id_by_name` and
    :pyfunc:`get_assumption_value_for_year` under the hood, but is provided for
    convenience.  Agents **could** call it and skip a hop, yet it is kept
    alongside more granular tools to keep the action space rich.
    """
    type_id = get_type_id_by_name("risk_free_rate", db_path)
    if type_id is None:
        return None
    return get_assumption_value_for_year(type_id, year, db_path)


# ---------------------------------------------------------------------------
# Generic numerical post-processing utilities (database-agnostic)
# ---------------------------------------------------------------------------

def compute_percent_change(old_value: float, new_value: float) -> float:
    """Compute percentage change from *old_value* to *new_value*.

    Formula::

        (new_value - old_value) / old_value * 100
    """
    if old_value == 0:
        raise ValueError("old_value must be non-zero to compute percent change")
    return (new_value - old_value) / old_value * 100.0


# ---------------------------------------------------------------------------
# Distractor / red-herring utilities (not required for the correct plan)
# ---------------------------------------------------------------------------

def get_risk_free_rate_projection(year: int, db_path: str = DB_PATH) -> Optional[float]:
    """Return *projected* risk-free rate for a future year (noise tool)."""
    type_id = get_type_id_by_name("risk_free_rate_projection", db_path)
    if type_id is None:
        return None
    return get_assumption_value_for_year(type_id, year, db_path)


def get_expected_life(year: int, db_path: str = DB_PATH) -> Optional[float]:
    """Return the expected option *life* (in years) — not needed for the task."""
    type_id = get_type_id_by_name("expected_life", db_path)
    if type_id is None:
        return None
    return get_assumption_value_for_year(type_id, year, db_path)
