from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Glue-layer that converts the helper functions in ``tools_augmented`` into
*smolagents* tools so that ``agent_runner.py`` can build a working agent using
its own reasoning logic.

Key responsibilities when this module is imported:
1. Make sure the **augmented** SQLite database exists and already contains the
   transportation / storage agreement rows.  Regenerates the DB on-the-fly if
   it is missing or corrupted.
2. Decorate each helper with ``@smolagents.tools.tool`` so the LLM can call it
   during execution.  The decorator requires *fully documented* docstrings –
   every parameter and return value is explicitly described.
3. Publish the decorated callables in the ``TOOLS`` list (the exact symbol
   that ``agent_runner.py`` imports).
"""

from pathlib import Path
from typing import List, Optional
import os
import sqlite3

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying helper layer – **no raw SQL leaks to the LLM**
# ---------------------------------------------------------------------------
from tools_augmented import (
    DB_PATH,
    list_agreements,
    get_agreement_id,
    list_cost_categories,
    get_category_id,
    list_components,
    get_component_id,
    get_amount_for_component,
    add_amounts,
)

import synthetic_db_generator_augmented as _db_gen

# ---------------------------------------------------------------------------
# 0️⃣  Ensure the augmented DB file exists and contains the required data
# ---------------------------------------------------------------------------

def _db_contains_required_data() -> bool:
    """Light-weight sanity-check for the SQLite file.

    Returns:
        ``True`` if the DB exists **and** already has the critical
        "Transportation and Storage Agreement" row inside *agreements*.
        ``False`` otherwise.
    """

    if not Path(DB_PATH).exists():
        return False

    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        # Table present?
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='agreements';")
        if cur.fetchone() is None:
            return False
        # Specific row present?
        cur.execute(
            "SELECT 1 FROM agreements WHERE name = ? LIMIT 1;",
            ("Transportation and Storage Agreement",),
        )
        return cur.fetchone() is not None
    except sqlite3.DatabaseError:
        return False
    finally:
        try:
            conn.close()
        except Exception:
            pass


# Re-create the DB only if the quick check failed.
if not _db_contains_required_data():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    _db_gen.create_augmented_database(DB_PATH)

# ---------------------------------------------------------------------------
# 1️⃣  *smolagents* compatible tool wrappers – **with complete docstrings**
# ---------------------------------------------------------------------------


@_make_tool
def list_agreements_tool() -> List[str]:
    """Return the names of **all** commercial agreements present.

    Args:
        None
    Returns:
        Alphabetically sorted list of agreement names.
    """

    return list_agreements()


@_make_tool
def get_agreement_id_tool(name: str) -> int:
    """Translate an agreement *name* into its internal numeric identifier.

    Args:
        name: Agreement name **exactly** as stored in the database
              (e.g., "Transportation and Storage Agreement").
    Returns:
        Unique integer ``agreement_id`` for the supplied *name*.

    Raises:
        ValueError: If *name* does not exist in the database.
    """

    aid: Optional[int] = get_agreement_id(name)
    if aid is None:
        raise ValueError(f"Unknown agreement name: {name}")
    return aid


@_make_tool
def list_cost_categories_tool(agreement_id: int) -> List[str]:
    """List cost-category names that belong to a specific agreement.

    Args:
        agreement_id: Numeric identifier returned by
                       ``get_agreement_id_tool``.
    Returns:
        Alphabetically sorted list of cost-category names for the agreement.
    """

    return list_cost_categories(agreement_id)


@_make_tool
def get_category_id_tool(name: str) -> int:
    """Convert a cost-category *name* into its internal identifier.

    Args:
        name: Exact cost-category title (e.g., "Transportation and Storage Costs").
    Returns:
        Integer ``category_id`` corresponding to *name*.

    Raises:
        ValueError: If the category name cannot be found.
    """

    cid: Optional[int] = get_category_id(name)
    if cid is None:
        raise ValueError(f"Unknown cost-category name: {name}")
    return cid


@_make_tool
def list_components_tool(category_id: int) -> List[str]:
    """Return component (fee-type) names inside a cost category.

    Args:
        category_id: Identifier obtained via ``get_category_id_tool``.
    Returns:
        Alphabetically sorted list of component names.
    """

    return list_components(category_id)


@_make_tool
def get_component_id_tool(name: str) -> int:
    """Translate a component *name* into its internal identifier.

    Args:
        name: Component title, e.g., "Transportation Fees".
    Returns:
        Integer ``component_id`` tied to *name*.

    Raises:
        ValueError: If the component name does not exist.
    """

    cid: Optional[int] = get_component_id(name)
    if cid is None:
        raise ValueError(f"Unknown component name: {name}")
    return cid


@_make_tool
def get_amount_for_component_tool(component_id: int, year: int) -> float:
    """Fetch the monetary amount (in millions of USD) for a component/year.

    Args:
        component_id: Identifier returned by ``get_component_id_tool``.
        year:         Fiscal year of interest (e.g., ``2017``).
    Returns:
        Monetary amount **in millions of USD** for the given pair.
    """

    return get_amount_for_component(component_id, year)


@_make_tool
def add_amounts_tool(values: List[float]) -> float:
    """Add several monetary amounts and round the total to one decimal place.

    Args:
        values: Sequence of numbers, each expressing millions of USD.
    Returns:
        Rounded sum (1 decimal place) of the input amounts.
    """

    return add_amounts(values)


# ---------------------------------------------------------------------------
# 2️⃣  Public list consumed by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    list_agreements_tool,
    get_agreement_id_tool,
    list_cost_categories_tool,
    get_category_id_tool,
    list_components_tool,
    get_component_id_tool,
    get_amount_for_component_tool,
    add_amounts_tool,
]
