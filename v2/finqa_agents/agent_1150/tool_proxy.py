from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Smol-Agents compatible proxy that exposes, through the @_make_tool decorator,
all the helpers implemented in ``tools_augmented.py``.

Why does this file exist?
The evaluation script (``agent_runner.py``) imports the list variable ``TOOLS``
and hands it to *smolagents* so that an LLM can call the functions while
solving the task.  For *smolagents* to be able to auto-generate the JSON
schema of every tool, each wrapper **must**:
1. Have proper *type annotations* for every parameter and the return value.
2. Include a docstring that documents *every* parameter under an ``Args:``
   section (otherwise smolagents raises a ``DocstringParsingException``).

This version satisfies both requirements.
"""

from pathlib import Path
from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Ensure the DB path used by tools_augmented points to the correct SQLite file
# irrespective of the current working directory from which the evaluator runs
# the code.
# ---------------------------------------------------------------------------
import tools_augmented as _ta  # noqa: E402 – imported after smolagents

_ta.DB_PATH = str(Path(__file__).with_name("synthetic_finance.db").resolve())

# ---------------------------------------------------------------------------
# Thin wrappers – one per underlying helper
# ---------------------------------------------------------------------------


@_make_tool
def list_all_acquisition_codes_tool() -> List[str]:
    """Return every acquisition code stored in the database.

    Returns:
        List[str]: Example – ``["FIS_GAMING", "XYZ_PAY", ...]``.
    """
    return _ta.list_all_acquisition_codes()


@_make_tool
def describe_acquisition_tool(acquisition_code: str) -> Dict[str, str]:  # type: ignore[override]
    """Retrieve a concise fact-sheet for a given acquisition.

    Args:
        acquisition_code (str): Public code that identifies the acquisition,
            e.g. ``"FIS_GAMING"``.

    Returns:
        Dict[str, str]: Keys are ``acquisition_id``, ``description`` and
        ``acquisition_date``.
    """
    return _ta.describe_acquisition(acquisition_code)


@_make_tool
def list_components_tool(acquisition_code: str) -> List[Dict[str, float]]:  # type: ignore[override]
    """List all accounting components (name + amount) for an acquisition.

    Args:
        acquisition_code (str): Public acquisition code (case-sensitive).

    Returns:
        List[Dict[str, float]]: Each dict has the keys ``component_name`` and
        ``amount`` (amount is expressed in *thousands* of USD).
    """
    return _ta.list_components(acquisition_code)


@_make_tool
def get_component_amount_tool(acquisition_code: str, component_name: str) -> float:  # type: ignore[override]
    """Fetch the monetary amount associated with a specific component line.

    Args:
        acquisition_code (str): Identifier of the acquisition.
        component_name  (str): Exact component name, e.g. ``"goodwill"``.

    Returns:
        float: Amount in **thousands of USD** for the requested component.
    """
    return _ta.get_component_amount(acquisition_code, component_name)


@_make_tool
def get_amount_of_goodwill_tool(acquisition_code: str) -> float:
    """Return the goodwill amount for the requested acquisition.

    Args:
        acquisition_code (str): Identifier of the acquisition.

    Returns:
        float: Goodwill amount (thousands USD).
    """
    return _ta.get_amount_of_goodwill(acquisition_code)


@_make_tool
def get_total_purchase_consideration_tool(acquisition_code: str) -> float:
    """Return the *total purchase consideration* for the requested acquisition.

    Args:
        acquisition_code (str): Identifier of the acquisition.

    Returns:
        float: Total purchase consideration (thousands USD).
    """
    return _ta.get_total_purchase_consideration(acquisition_code)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> str:  # noqa: E501
    """Convert a ratio to a formatted percentage string.

    Args:
        numerator   (float): Numerator of the fraction.
        denominator (float): Denominator (must be non-zero).
        decimals    (int, optional): Number of decimal places. Default is ``1``.

    Returns:
        str: Percentage formatted like ``"39.7%"``.
    """
    return _ta.calculate_percentage(numerator, denominator, decimals)


# -------------------------- Noisy / auxiliary helpers -----------------------

@_make_tool
def get_component_category_tool(component_name: str) -> str:
    """Return the accounting category label for a component.

    Args:
        component_name (str): Component name (case-insensitive).

    Returns:
        str: Category label, e.g. ``"intangible"`` or ``"liability"``.
    """
    return _ta.get_component_category(component_name)


@_make_tool
def list_components_by_category_tool(acquisition_code: str, category_label: str) -> List[str]:  # type: ignore[override]
    """List component names that belong to a given accounting category.

    Args:
        acquisition_code (str): Identifier of the acquisition.
        category_label  (str): Category filter, e.g. ``"intangible"``.

    Returns:
        List[str]: Component names satisfying the criteria.
    """
    return _ta.list_components_by_category(acquisition_code, category_label)


# ---------------------------------------------------------------------------
# Public list imported by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_acquisition_codes_tool,
    describe_acquisition_tool,
    list_components_tool,
    get_component_amount_tool,
    get_amount_of_goodwill_tool,
    get_total_purchase_consideration_tool,
    calculate_percentage_tool,
    get_component_category_tool,
    list_components_by_category_tool,
]