from __future__ import annotations

"""tool_proxy.py
-----------------
Expose the domain-specific helpers from *tools_augmented.py* as **smolagents**
"tools" so that they can be invoked by an LLM via function-calling.

Every wrapper below:
• Is decorated with ``@_make_tool`` so that *smolagents* can convert the
  Python call-signature into a JSON schema.
• Contains fully-specified docstrings (Args / Returns) – this is required by
  *smolagents*’ schema generator.

The final list ``TOOLS`` is imported by ``agent_runner.py``.
"""

from typing import List, Tuple, Optional

from tools_augmented import (
    list_stock_classes_by_type,
    get_share_count,
    list_all_class_types,
    get_closing_price,
    list_corporate_actions,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools – directly relevant to the target question                      #
###############################################################################

@_make_tool
def list_stock_classes_by_type_tool(class_type: str) -> List[str]:
    """Return all stock-class names that belong to *class_type*.

    Args:
        class_type: One of the literal strings ``"A"``, ``"B"`` or
            ``"PREFERRED"`` (case-insensitive).

    Returns:
        A list of stock-class names ordered alphabetically.
    """
    return list_stock_classes_by_type(class_type)


@_make_tool
def get_share_count_tool(stock_class_name: str, year: int) -> float:
    """Return the share-count (in thousands) for a given stock class & year.

    Args:
        stock_class_name: Exact stock-class label, e.g. ``"class b-3 common stock"``.
        year: Four-digit fiscal year (e.g. 2009).

    Returns:
        Share count expressed in *thousands* (floating point).
    """
    return get_share_count(stock_class_name, year)

###############################################################################
# Supplementary / distraction tools – not required for the optimal answer    #
###############################################################################

@_make_tool
def list_all_class_types_tool() -> List[str]:
    """List all distinct *class_type* identifiers present in the database.

    Args:
        None
    Returns:
        A list such as ``["A", "B", "PREFERRED"]``.
    """
    return list_all_class_types()


@_make_tool
def get_closing_price_tool(stock_class_name: str, date_iso: str) -> Optional[float]:
    """Return the closing price (USD) for a stock class on a specific date.

    Args:
        stock_class_name: Stock-class label, e.g. ``"class a common stock"``.
        date_iso: Calendar date in ISO format ``YYYY-MM-DD``.

    Returns:
        The closing price in USD if available, otherwise ``None``.
    """
    return get_closing_price(stock_class_name, date_iso)


@_make_tool
def list_corporate_actions_tool(year: int) -> List[Tuple[str, str, str]]:
    """Return corporate actions recorded for *year*.

    Args:
        year: Four-digit calendar year (e.g. 2009).

    Returns:
        A list of tuples ``(action_date, stock_class_name, description)``.
    """
    return list_corporate_actions(year)

###############################################################################
# Public export – list of the wrapped tools                                  #
###############################################################################

TOOLS = [
    list_stock_classes_by_type_tool,
    get_share_count_tool,
    list_all_class_types_tool,
    get_closing_price_tool,
    list_corporate_actions_tool,
]
