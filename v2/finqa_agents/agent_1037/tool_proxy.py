from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
Bridge layer between *smolagents* and the raw domain helpers defined in
``tools_augmented.py``.

The file exposes a list named ``TOOLS`` that the evaluation script
(`agent_runner.py`) imports.  Each underlying helper is wrapped with the
``@tool`` decorator from *smolagents* so that the LLM can call it at
runtime.
"""

from typing import List, Dict, Any
import os

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers (raw, undecorated)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    get_company_id,
    list_eps_types,
    get_eps_type_id,
    fetch_eps_value,
    calculate_percentage_change,
    get_company_revenue,  # distractor
    DB_PATH,
)

# Ensure that the backing SQLite DB exists even if the evaluator imports the
# tool layer before running any setup scripts.
from synthetic_db_generator_augmented import build_augmented_db

if not os.path.exists(DB_PATH):
    # Create parent directory defensively (handles "./" case as well)
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    build_augmented_db(DB_PATH)

# ---------------------------------------------------------------------------
# 🛠️  Wrapped tools (each must have explicit type hints for smolagents)      
# ---------------------------------------------------------------------------

@_make_tool
def list_all_companies_tool() -> List[Dict[str, Any]]:  # noqa: D401
    """Return every company present in the database.

    Returns:
        List[Dict[str, Any]]: Each element has keys ``id``, ``ticker`` and
        ``name``.
    """
    return list_all_companies()


@_make_tool
def get_company_id_tool(identifier: str) -> int:
    """Convert a company identifier to its internal id.

    Args:
        identifier (str): Ticker symbol (e.g. ``"BLL"``) *or* full company
            name (e.g. ``"Ball Corporation"``); case-insensitive.

    Returns:
        int: Surrogate ``company_id``.
    """
    return get_company_id(identifier)


@_make_tool
def list_eps_types_tool() -> List[str]:
    """List all EPS type labels available in the system.

    Returns:
        List[str]: Labels such as ``"adjusted"`` or ``"as_reported"``.
    """
    return list_eps_types()


@_make_tool
def get_eps_type_id_tool(label: str) -> int:
    """Translate an EPS label to its internal ``eps_type_id``.

    Args:
        label (str): EPS label (case-insensitive), e.g. ``"adjusted"`` or
            ``"as_reported"``.

    Returns:
        int: Internal ``eps_type_id`` corresponding to the label.
    """
    return get_eps_type_id(label)


@_make_tool
def fetch_eps_value_tool(company_id: int, year: int, eps_type_id: int) -> float:
    """Retrieve the EPS value (USD per diluted share).

    Args:
        company_id (int): Internal company id.
        year (int): Fiscal year (e.g. 2010).
        eps_type_id (int): Internal EPS type id.

    Returns:
        float: Numeric EPS value.
    """
    return fetch_eps_value(company_id, year, eps_type_id)


@_make_tool
def calculate_percentage_change_tool(previous: float, current: float) -> float:
    """Compute the percentage change between two numbers.

    Args:
        previous (float): Earlier value.
        current (float): Later value.

    Returns:
        float: Percentage change calculated as ``((current - previous) / previous) * 100``.
    """
    return calculate_percentage_change(previous, current)


# ───────────────────────────────── Distractor tool ─────────────────────────
@_make_tool
def get_company_revenue_tool(identifier: str, year: int) -> float:
    """Return revenue for the specified company and year (millions USD).

    Args:
        identifier (str): Company ticker or name.
        year (int): Fiscal year.

    Returns:
        float: Revenue expressed in millions of USD.
    """
    return get_company_revenue(identifier, year)


# ---------------------------------------------------------------------------
# Public export – list of wrapped tool functions
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_companies_tool,
    get_company_id_tool,
    list_eps_types_tool,
    get_eps_type_id_tool,
    fetch_eps_value_tool,
    calculate_percentage_change_tool,
    get_company_revenue_tool,  # distractor
]
