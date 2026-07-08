from __future__ import annotations

"""tool_proxy.py

This module exposes the helpers contained in *tools_augmented.py* as
*smolagents*-compatible tools.  `agent_runner.py` imports the symbol
``TOOLS`` from here and passes it to a `ToolCallingAgent` at runtime.

Every wrapped function MUST have:
• Proper Python type annotations; *and*
• A docstring that documents **all** parameters, otherwise *smolagents*
  raises a `DocstringParsingException` when it tries to auto-generate the
  JSON schema for the function.
"""

from typing import List, Tuple, Optional

from tools_augmented import (
    get_acquisition_id_by_target,
    list_financial_items,
    get_item_amount,
    compute_percentage,
    prettify_percentage,
    # ---- distraction helpers -------------------------------------------------
    get_fx_rate,
    list_quarterly_eps,
    acquisition_exists,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools – directly useful for the goodwill-percentage task               #
###############################################################################


@_make_tool
def get_acquisition_id_by_target_tool(target_name: str) -> Optional[int]:
    """Return the *acquisition_id* that corresponds to a company name.

    Args:
        target_name: The (case-insensitive) name of the acquisition target –
            e.g. ``"Implex"``.

    Returns:
        The primary-key ``acquisition_id`` if it exists, otherwise ``None``.
    """

    return get_acquisition_id_by_target(target_name)


@_make_tool
def list_financial_items_tool(acquisition_id: int) -> List[Tuple[str, float]]:
    """List every financial line-item recorded for a given acquisition.

    Args:
        acquisition_id: The primary-key identifier of the acquisition
            (obtained from ``get_acquisition_id_by_target``).

    Returns:
        A list of ``(item_name, amount_millions)`` tuples ordered
        alphabetically by *item_name*.
    """

    return list_financial_items(acquisition_id)


@_make_tool
def get_item_amount_tool(acquisition_id: int, item_name: str) -> float:
    """Fetch the dollar amount for one line-item inside an acquisition.

    Args:
        acquisition_id: Primary-key ID of the acquisition.
        item_name: The descriptive label of the line-item – e.g. ``"goodwill"``
            or ``"net assets acquired"`` (case-insensitive).

    Returns:
        The monetary amount in *millions of USD* associated with the
        requested line-item.
    """

    return get_item_amount(acquisition_id, item_name)


@_make_tool
def compute_percentage_tool(
    numerator: float, 
    denominator: float, 
    decimals: int = 1,
) -> float:
    """Compute ``numerator / denominator × 100`` rounded to *decimals* places.

    Args:
        numerator: The value that forms the numerator of the ratio.
        denominator: The value that forms the denominator (must be non-zero).
        decimals: Number of decimal places to round the final percentage to.
            Defaults to ``1``.

    Returns:
        The computed percentage as a ``float``.
    """

    return compute_percentage(numerator, denominator, decimals)


@_make_tool
def prettify_percentage_tool(value: float) -> str:
    """Convert a numeric percentage into a human-readable string.

    Args:
        value: A numeric percentage – e.g. ``39.8``.

    Returns:
        A string representation with a trailing percent sign, such as
        ``"39.8%"``.
    """

    return prettify_percentage(value)

###############################################################################
# Supplementary / distraction tools – not required for the optimal solution   #
###############################################################################


@_make_tool
def get_fx_rate_tool(ccy: str, asof_dt: str) -> Optional[float]:
    """Look up the USD/CCY FX rate for a specific date.

    Args:
        ccy: ISO currency code – e.g. ``"EUR"`` or ``"JPY"``.
        asof_dt: ISO-formatted date string ``YYYY-MM-DD``.

    Returns:
        The FX rate as a ``float`` if it exists, otherwise ``None``.
    """

    return get_fx_rate(ccy, asof_dt)


@_make_tool
def list_quarterly_eps_tool() -> List[Tuple[str, float]]:
    """Retrieve all stored quarterly diluted EPS figures.

    Args:
        None

    Returns:
        A list of ``(fiscal_qtr, eps_diluted)`` tuples sorted newest-first.
    """

    return list_quarterly_eps()


@_make_tool
def acquisition_exists_tool(target_name: str) -> bool:
    """Check whether a company appears in the *acquisitions* table.

    Args:
        target_name: Name of the company to test for – e.g. ``"Implex"``.

    Returns:
        ``True`` if a matching acquisition record exists, otherwise ``False``.
    """

    return acquisition_exists(target_name)

###############################################################################
# Public export recognised by agent_runner.py                                 #
###############################################################################

TOOLS = [
    # Core helpers
    get_acquisition_id_by_target_tool,
    list_financial_items_tool,
    get_item_amount_tool,
    compute_percentage_tool,
    prettify_percentage_tool,
    # Distraction helpers
    get_fx_rate_tool,
    list_quarterly_eps_tool,
    acquisition_exists_tool,
]
