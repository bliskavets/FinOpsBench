from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helpers defined in *tools_augmented.py* as **smolagents** tools so
that `agent_runner.py` can simply import a single ``TOOLS`` list.

The *@tool* decorator from *smolagents* inspects the function signature **and**
its docstring to build a JSON schema that will later be sent to the model for
function calling.  The parser understands **Google-style** docstrings (``Args:``
/ ``Returns:``) and a subset of *NumPy* style.  Using any other section names
(e.g. ``Parameters``) leads to a `DocstringParsingException`.  The wrappers
below therefore follow the Google conventions strictly.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying implementations -------------------------------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_snapshot_id,
    list_component_types,
    get_component_amount,
    get_all_component_amounts,
    add_numbers,
    get_average_obligation,
)

# ---------------------------------------------------------------------------
# Thin, well-documented wrappers -------------------------------------------
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[str]:
    """Return all company names present in the synthetic database.

    Returns:
        List[str]: A list where each entry is the exact company name stored in
        the DB (e.g. ``["ExxonMobil", "Marathon", "Shell"]``).
    """

    return list_companies()


@_make_tool
def get_snapshot_id_tool(company_name: str, fiscal_year: int) -> int:
    """Return the *snapshot_id* for a given company and fiscal year.

    Args:
        company_name (str): The exact company name, e.g. ``"Marathon"``.
        fiscal_year (int): Calendar year that ends on 31-Dec, e.g. ``2003``.

    Returns:
        int: Primary-key value of the corresponding row in
        ``obligation_snapshots``.
    """

    return get_snapshot_id(company_name, fiscal_year)


@_make_tool
def list_component_types_tool(snapshot_id: int) -> List[str]:
    """List all component categories available for the snapshot.

    Args:
        snapshot_id (int): The identifier obtained from
            :pyfunc:`get_snapshot_id_tool`.

    Returns:
        List[str]: Component type names such as ``"base"``, ``"accretion"``,
        ``"revision"``.
    """

    return list_component_types(snapshot_id)


@_make_tool
def get_component_amount_tool(snapshot_id: int, component_type: str) -> int:
    """Retrieve the dollar amount (in millions) for **one** component.

    Args:
        snapshot_id (int): Identifier of the snapshot (row in
            ``obligation_snapshots``).
        component_type (str): Category of the component to fetch, e.g.
            ``"base"``.

    Returns:
        int: Amount expressed in **millions of USD** for the requested
        component.
    """

    return get_component_amount(snapshot_id, component_type)


@_make_tool
def get_all_component_amounts_tool(snapshot_id: int) -> Dict[str, int]:
    """Return a mapping *component_type → amount* for the whole snapshot.

    Args:
        snapshot_id (int): Identifier of the snapshot (row in
            ``obligation_snapshots``).

    Returns:
        Dict[str, int]: A dictionary where keys are component types and values
        are amounts (millions of USD).
    """

    return get_all_component_amounts(snapshot_id)


@_make_tool
def add_numbers_tool(numbers: List[int]) -> int:
    """Return the arithmetic sum of a list of integers.

    Args:
        numbers (List[int]): Sequence of integers to add together.

    Returns:
        int: The sum of all values in *numbers*.
    """

    return add_numbers(numbers)


@_make_tool
def get_average_obligation_tool(company_name: str) -> float:
    """Compute the average year-end obligation for *company_name*.

    Args:
        company_name (str): The exact company name as stored in the database.

    Returns:
        float: Arithmetic mean (in millions of USD) of all year-end obligations
        recorded for the company.  Note that this tool is **not required** for
        the main task but is exposed for completeness.
    """

    return get_average_obligation(company_name)


# ---------------------------------------------------------------------------
# Public list consumed by `agent_runner.py` ----------------------------------
# ---------------------------------------------------------------------------
TOOLS = [
    list_companies_tool,
    get_snapshot_id_tool,
    list_component_types_tool,
    get_component_amount_tool,
    get_all_component_amounts_tool,
    add_numbers_tool,
    get_average_obligation_tool,
]
