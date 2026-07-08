from __future__ import annotations

"""tool_proxy.py
------------------
Expose the helpers in ``tools_augmented.py`` as *smolagents*-compatible tools.
The variable ``TOOLS`` – imported by *agent_runner.py* – must be a list of
callables that are ALREADY decorated with ``@smolagents.tools.tool`` so that
smolagents can auto-generate a JSON schema for each one.

The previous version failed because the docstrings were written in *NumPy*
style ("Parameters\n ----------"), which the docstring parser used by
smolagents did **not** recognise.  Here we switch to *Google* style docstrings
("Args:") and provide a short, explicit description for **every** argument so
schema generation succeeds.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying helper functions (plain Python, NOT yet tools)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_events,
    get_event_id_by_name,
    list_adjustment_categories,
    get_category_id,
    get_adjustment_amount_for_event,
    list_adjustments_for_event,
    absolute_value,
    calculate_percentage,
    fetch_currency_full_name,
)

# ---------------------------------------------------------------------------
# Wrap each helper with @_make_tool and *Google-style* docstrings.
# ---------------------------------------------------------------------------


@_make_tool
def list_events_tool() -> List[str]:
    """Return the names of all accounting events stored in the synthetic DB.

    Returns:
        A list of event names sorted alphabetically.
    """

    return list_events()


@_make_tool
def get_event_id_by_name_tool(event_name: str) -> Optional[int]:
    """Convert an event’s human-readable name to its internal ID.

    Args:
        event_name: Exact name of the event as returned by ``list_events_tool``.

    Returns:
        The numeric ID for *event_name* if it exists, otherwise ``None``.
    """

    return get_event_id_by_name(event_name)


@_make_tool
def list_adjustment_categories_tool() -> List[str]:
    """List all adjustment category labels (e.g. "gross", "tax").

    Returns:
        A list of category names present in the database.
    """

    return list_adjustment_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> Optional[int]:
    """Translate a category label into its internal ID.

    Args:
        category_name: Label such as "gross" or "tax" obtained from
            ``list_adjustment_categories_tool``.

    Returns:
        The ID associated with *category_name*, or ``None`` if the category
        does not exist.
    """

    return get_category_id(category_name)


@_make_tool
def get_adjustment_amount_for_event_tool(
    event_id: int,
    category_id: int,
    currency: str = "USD",
) -> float:
    """Retrieve the first matching adjustment amount for an event/category.

    Args:
        event_id: Numeric ID of the accounting event.
        category_id: Numeric ID of the adjustment category.
        currency: Three-letter ISO currency code to filter by (default "USD").

    Returns:
        The adjustment amount stored in the database.
    """

    return get_adjustment_amount_for_event(event_id, category_id, currency=currency)


@_make_tool
def list_adjustments_for_event_tool(event_name: str) -> List[Tuple[str, float]]:
    """Return (category_name, amount) pairs for the given event in USD.

    Args:
        event_name: Human-readable name of the event.

    Returns:
        A list of ``(category_name, amount)`` tuples where the currency is
        "USD".
    """

    return list_adjustments_for_event(event_name)


@_make_tool
def absolute_value_tool(number: float) -> float:
    """Return the absolute (non-negative) value of *number*.

    Args:
        number: Any real number.

    Returns:
        The magnitude of *number* (i.e. ``abs(number)``).
    """

    return absolute_value(number)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, rounding: int = 1) -> str:
    """Compute numerator / denominator × 100 and format as a percentage.

    Args:
        numerator: The part value (top of the fraction).
        denominator: The whole value (bottom of the fraction). Must be non-zero.
        rounding: Number of decimal places to include (default 1).

    Returns:
        A string such as "12.7%".
    """

    return calculate_percentage(numerator, denominator, rounding=rounding)


@_make_tool
def fetch_currency_full_name_tool(code: str) -> Optional[str]:
    """Return the full ISO-4217 currency name for *code*.

    Args:
        code: Three-letter currency code (e.g. "USD").

    Returns:
        The full currency name, or ``None`` if *code* is unrecognised.
    """

    return fetch_currency_full_name(code)


# ---------------------------------------------------------------------------
# Public list of tool callables expected by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_events_tool,
    get_event_id_by_name_tool,
    list_adjustment_categories_tool,
    get_category_id_tool,
    get_adjustment_amount_for_event_tool,
    list_adjustments_for_event_tool,
    absolute_value_tool,
    calculate_percentage_tool,
    fetch_currency_full_name_tool,  # non-essential but exposed
]
