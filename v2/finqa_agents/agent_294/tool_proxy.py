from __future__ import annotations
"""tool_proxy.py
A compatibility layer exposing the domain-specific functions from
`tools_augmented.py` as *smolagents* tools.

The *smolagents.tools.tool* decorator introspects the wrapped function’s
signature **and** its docstring in order to build a JSON schema that is sent to
LLM back-ends which support function calling (e.g. OpenAI, Anthropic, etc.).

Therefore every argument appearing in the signature **must** be documented
inside the docstring.  If even one parameter is missing, smolagents raises a
`DocstringParsingException`, which is what the original version of this file
ran into.

The functions below keep the same business logic as before; only their
docstrings have been expanded so that each parameter and the return value are
properly described.  With these changes `agent_runner.py` can import
`tool_proxy.TOOLS` and run without errors.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific functions to expose                                         
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_fiscal_years,
    get_period_id_for_year,
    get_period_end_date,
    get_inventory_amount,
    calculate_difference,
    cfo_effect_from_inventory_change,
    get_currency_description,
    list_valuation_methods,
)

# ---------------------------------------------------------------------------
# Tool wrappers                                                               
# ---------------------------------------------------------------------------


@_make_tool
def list_available_fiscal_years_tool() -> List[int]:
    """Return a sorted list of fiscal years for which inventory data exist.

    Args:
        None

    Returns:
        List[int]: Sorted fiscal-year integers present in the synthetic DB.
    """

    return list_available_fiscal_years()


@_make_tool
def get_period_id_for_year_tool(fiscal_year: int) -> int:
    """Translate *fiscal_year* into its internal fiscal-period identifier.

    Args:
        fiscal_year (int): The fiscal year (e.g. ``2016``) whose full-year
            period ID is requested.

    Returns:
        int: Primary-key ID of the corresponding row in ``fiscal_periods``.
    """

    return get_period_id_for_year(fiscal_year)


@_make_tool
def get_period_end_date_tool(period_id: int) -> str:
    """Return the calendar date on which the specified fiscal period ended.

    Args:
        period_id (int): Primary-key identifier obtained from
            ``get_period_id_for_year_tool``.

    Returns:
        str: ISO-formatted date string (``YYYY-MM-DD``).
    """

    return get_period_end_date(period_id)


@_make_tool
def get_inventory_amount_tool(
    period_id: int,
    valuation_method_code: str,
    gross_or_net: str = "NET",
) -> int:
    """Fetch an inventory amount (in THOUSANDS of USD) from the database.

    Args:
        period_id (int): Identifier of the fiscal period (full-year).
        valuation_method_code (str): Valuation method code such as ``"LIFO"``
            or ``"FIFO"``.
        gross_or_net (str, optional): Either ``"NET"`` (default) or
            ``"GROSS"`` – mirrors the disclosure terminology.

    Returns:
        int: Inventory balance stored in the DB (thousands USD).
    """

    return get_inventory_amount(period_id, valuation_method_code, gross_or_net)


@_make_tool
def calculate_difference_tool(start_value: int, end_value: int) -> int:
    """Compute *end_value − start_value*.

    Args:
        start_value (int): Beginning amount (thousands USD).
        end_value (int): Ending amount (thousands USD).

    Returns:
        int: Positive number indicates an increase; negative a decrease.
    """

    return calculate_difference(start_value, end_value)


@_make_tool
def cfo_effect_from_inventory_change_tool(change_thousands: int) -> int:
    """Convert an inventory change into its Cash-Flow-from-Operations impact.

    Args:
        change_thousands (int): Change in inventory (thousands USD). Positive
            means an increase; negative means a decrease.

    Returns:
        int: CFO impact in thousands USD (inventory increase ⇒ negative sign).
    """

    return cfo_effect_from_inventory_change(change_thousands)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not required for solving the task      
# ---------------------------------------------------------------------------


@_make_tool
def get_currency_description_tool(code: str) -> Optional[str]:
    """Return the human-readable description of a currency code.

    Args:
        code (str): ISO currency code (e.g. ``"USD"``).

    Returns:
        Optional[str]: Textual description, or ``None`` if the code is absent.
    """

    return get_currency_description(code)


@_make_tool
def list_valuation_methods_tool() -> List[str]:
    """List all valuation-method codes available in the database.

    Args:
        None

    Returns:
        List[str]: For example ``["FIFO", "LIFO"]``.
    """

    return list_valuation_methods()


# ---------------------------------------------------------------------------
# Public collection imported by *agent_runner.py*                            
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_fiscal_years_tool,
    get_period_id_for_year_tool,
    get_period_end_date_tool,
    get_inventory_amount_tool,
    calculate_difference_tool,
    cfo_effect_from_inventory_change_tool,
    # Decoy / supplementary tools
    get_currency_description_tool,
    list_valuation_methods_tool,
]