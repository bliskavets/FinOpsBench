"""tool_proxy.py
================================================
Expose the domain-specific helper functions contained in `tools_augmented.py`
as JSON-schema compatible *smolagents* tools so they can be consumed by
`agent_runner.py`.

The module performs four tasks:
1. Ensure that the **augmented** synthetic SQLite database exists (and is
   fresh) *before* any tool is invoked.
2. Import the raw helper functions only after the DB is safe to query.
3. Wrap each helper with the `@_make_tool` decorator from *smolagents* so that
   its signature / docstring can be auto-converted into a JSON schema.
4. Publish a list named ``TOOLS`` that the runner imports.
"""
from __future__ import annotations

from pathlib import Path
import sqlite3
from typing import List

from smolagents.tools import tool as _make_tool  # decorator that creates Tool objects

# ---------------------------------------------------------------------------
# 1️⃣  Safeguard – build the *augmented* DB if it is missing or stale
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_database  # local import, lightweight

DB_PATH = Path("synthetic_finance.db")

def _ensure_augmented_db() -> None:
    """Create the augmented DB if it is missing **or** stale.

    A database is deemed *stale* if it lacks the table ``fiscal_years`` which
    exists only in the augmented schema.  In such a case we delete it and
    rebuild via ``build_database``.
    """
    needs_rebuild = False

    if not DB_PATH.exists():
        needs_rebuild = True
    else:
        try:
            with sqlite3.connect(DB_PATH) as conn:
                cur = conn.cursor()
                cur.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='fiscal_years';"
                )
                if cur.fetchone() is None:
                    needs_rebuild = True  # the DB is from an older (baseline) generator
        except sqlite3.DatabaseError:
            # Corrupt or unreadable DB – safest to rebuild
            needs_rebuild = True

    if needs_rebuild:
        if DB_PATH.exists():
            DB_PATH.unlink()
        build_database(DB_PATH)

# Perform the check at import time so subsequent queries succeed.
_ensure_augmented_db()

# ---------------------------------------------------------------------------
# 2️⃣  Import domain-specific helper functions (safe now that DB exists)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_grant_types,
    get_grant_type_id,
    get_fiscal_year_id,
    fetch_grant_fair_value,
    calculate_percentage_change,
    # Distractor tools
    get_expected_volatility,
    get_risk_free_rate,
)

# ---------------------------------------------------------------------------
# 3️⃣  Wrap helpers using @_make_tool with *complete* docstrings that satisfy
#     smolagents' docstring-to-schema parser (all params documented).
# ---------------------------------------------------------------------------


@_make_tool
def list_available_grant_types_tool() -> List[str]:
    """Return all grant-type codes that exist in the synthetic database.

    Args:
        None

    Returns:
        A list of grant-type codes such as ["OPT", "PSU", "RSU"].
    """
    return list_available_grant_types()


@_make_tool
def get_grant_type_id_tool(grant_code: str) -> int:
    """Translate a grant-type *code* (e.g. "PSU") into its internal numeric ID.

    Args:
        grant_code: Short grant-type code present in the database (e.g., "PSU").

    Returns:
        Integer surrogate primary-key for the specified grant type.
    """
    return get_grant_type_id(grant_code)


@_make_tool
def get_fiscal_year_id_tool(year: int) -> int:
    """Return the internal fiscal-year ID that corresponds to *year*.

    Args:
        year: Calendar year such as 2018.

    Returns:
        Surrogate primary-key from the ``fiscal_years`` table.
    """
    return get_fiscal_year_id(year)


@_make_tool
def fetch_grant_fair_value_tool(fiscal_year_id: int, grant_type_id: int) -> float:
    """Fetch the grant-date fair value for a given fiscal-year / grant-type pair.

    Args:
        fiscal_year_id: Output of ``get_fiscal_year_id_tool``.
        grant_type_id:  Output of ``get_grant_type_id_tool``.

    Returns:
        Fair value per share expressed in USD.
    """
    return fetch_grant_fair_value(fiscal_year_id, grant_type_id)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Calculate the percentage change from *old_value* to *new_value*.

    Args:
        new_value: More recent value (numerator).
        old_value: Earlier baseline value (denominator).

    Returns:
        Percentage change where a positive number indicates an increase.
    """
    return calculate_percentage_change(new_value, old_value)


# ------------------------------ Distractor tools -----------------------------

@_make_tool
def get_expected_volatility_tool(year: int) -> float:
    """Return the expected stock-price volatility assumption for *year*.

    Args:
        year: Calendar year whose volatility assumption is requested.

    Returns:
        Expected volatility expressed as a percentage (e.g., 17.2).
    """
    return get_expected_volatility(year)


@_make_tool
def get_risk_free_rate_tool(year: int) -> float:
    """Return the risk-free interest-rate assumption for *year*.

    Args:
        year: Calendar year whose risk-free rate assumption is requested.

    Returns:
        Risk-free rate expressed as a percentage (e.g., 2.36).
    """
    return get_risk_free_rate(year)

# ---------------------------------------------------------------------------
# 4️⃣  Public list of Tool objects used by ``agent_runner.py``
# ---------------------------------------------------------------------------
TOOLS = [
    list_available_grant_types_tool,
    get_grant_type_id_tool,
    get_fiscal_year_id_tool,
    fetch_grant_fair_value_tool,
    calculate_percentage_change_tool,
    # Distractors
    get_expected_volatility_tool,
    get_risk_free_rate_tool,
]
