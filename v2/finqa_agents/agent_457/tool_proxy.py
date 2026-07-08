from __future__ import annotations

"""tool_proxy.py
Expose the augmented-database helper functions as *smolagents* tools so that
`agent_runner.py` (or any other script) can load and use them without having
to import the full `agent.py` implementation logic.

Each function from `tools_augmented.py` is wrapped with the
`@smolagents.tools.tool` decorator, which equips the function with a JSON
schema that the LLM can discover and call at runtime.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_goodwill_on_date,
    get_latest_goodwill,
    get_fair_value_percent_on_date,
    get_allocated_book_value_on_date,
    list_reporting_units_by_region,
    multiply_numbers,
)

###############################################################################
# Primary – required – tools
###############################################################################


@_make_tool
def get_goodwill_on_date_tool(reporting_unit_name: str, effective_date: str) -> int:  # noqa: D401
    """Return goodwill (in millions of USD) for a reporting unit on a date.

    Args:
        reporting_unit_name: Human-readable reporting-unit label
                             (e.g. "EMEA Regional Consumer Banking").
        effective_date: Balance-sheet date in ISO-8601 ``YYYY-MM-DD`` format.

    Returns:
        Goodwill amount expressed in **millions** of U.S. dollars.
    """
    return get_goodwill_on_date(reporting_unit_name, effective_date)


@_make_tool
def get_latest_goodwill_tool(reporting_unit_name: str) -> int:  # noqa: D401
    """Return the most recent goodwill (millions of USD) for a reporting unit.

    Args:
        reporting_unit_name: Name of the reporting unit.

    Returns:
        Latest goodwill amount (millions of USD) recorded in the database.
    """
    return get_latest_goodwill(reporting_unit_name)


@_make_tool
def get_fair_value_percent_on_date_tool(reporting_unit_name: str, test_date: str) -> int:  # noqa: D401
    """Return fair-value-to-book percentage for a reporting unit on a test date.

    Args:
        reporting_unit_name: Name of the reporting unit.
        test_date: Date of the goodwill-impairment test in ``YYYY-MM-DD`` format.

    Returns:
        Fair-value-to-book percentage (integer).
    """
    return get_fair_value_percent_on_date(reporting_unit_name, test_date)


@_make_tool
def get_allocated_book_value_on_date_tool(reporting_unit_name: str, test_date: str) -> int:  # noqa: D401
    """Return allocated book value (millions USD) used in a fair-value test.

    Args:
        reporting_unit_name: Name of the reporting unit.
        test_date: Date the test was performed (``YYYY-MM-DD``).

    Returns:
        Allocated book value in millions of USD.
    """
    return get_allocated_book_value_on_date(reporting_unit_name, test_date)


@_make_tool
def list_reporting_units_by_region_tool(region_code: str) -> List[str]:  # noqa: D401
    """List reporting-unit names that belong to a geographic region.

    Args:
        region_code: Region identifier such as ``"EMEA"``, ``"APAC"`` or ``"NA"``.

    Returns:
        Alphabetically-sorted list of reporting-unit names.
    """
    return list_reporting_units_by_region(region_code)


@_make_tool
def multiply_numbers_tool(a: int, b: int) -> int:  # noqa: D401
    """Multiply two integers and return the product.

    Args:
        a: First integer factor.
        b: Second integer factor.

    Returns:
        The product ``a × b``.
    """
    return multiply_numbers(a, b)

###############################################################################
# The master list consumed by agent_runner.py
###############################################################################

TOOLS = [
    get_goodwill_on_date_tool,
    get_latest_goodwill_tool,
    get_fair_value_percent_on_date_tool,
    get_allocated_book_value_on_date_tool,
    list_reporting_units_by_region_tool,
    multiply_numbers_tool,
]
