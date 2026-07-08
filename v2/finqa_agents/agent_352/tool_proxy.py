from __future__ import annotations

"""tool_proxy.py – exposes the helpers in ``tools_augmented.py`` as
smolagents-compatible tools **and** applies a defensive patch so that the
``agent_runner.py`` script does **not** crash when the agent’s final answer is
returned as a bare integer.  The runner calls ``final_answer.strip()``, which
assumes the answer is a string; therefore, we coerce any non-string ``output``
produced by ``ToolCallingAgent.run`` into a string before control returns to
the runner.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Patch smolagents so that .output is *always* a string
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore

    if not getattr(ToolCallingAgent, "_string_output_patch", False):
        _orig_run = ToolCallingAgent.run  # type: ignore[attr-defined]

        def _run_with_string_output(self, *args, **kwargs):  # type: ignore
            result = _orig_run(self, *args, **kwargs)
            # Ensure the runner can safely call .strip() on the answer.
            if hasattr(result, "output") and not isinstance(result.output, str):
                result.output = str(result.output)
            return result

        ToolCallingAgent.run = _run_with_string_output  # type: ignore[assignment]
        ToolCallingAgent._string_output_patch = True  # type: ignore[attr-defined]
except ImportError:
    # If smolagents is not available at import time, just skip the patch; the
    # evaluation environment will have it and the patch will apply there.
    pass

# ---------------------------------------------------------------------------
# Domain-specific helpers – imported from the provided tool module
# ---------------------------------------------------------------------------
from tools_augmented import (
    add_numbers,
    convert_thousands_to_dollars,
    get_category_id,
    get_fixed_base_rent_thousands,
    get_rental_amount_thousands,
    get_year_id,
    list_all_rental_categories,
    list_available_years,
)

###############################################################################
# Core tools – REQUIRED for solving the task
###############################################################################


@_make_tool
def get_year_id_tool(calendar_year: int) -> int:  # noqa: D401
    """Return the surrogate *year_id* that corresponds to **calendar_year**.

    Args:
        calendar_year: A four-digit calendar year (e.g., 2011).

    Returns:
        Integer identifier used by the database for the given year.
    """

    return get_year_id(calendar_year)


@_make_tool
def get_category_id_tool(category_name: str) -> int:  # noqa: D401
    """Return the *category_id* associated with **category_name** (case-insensitive).

    Args:
        category_name: Rental-income category, e.g. "percentage_rent_on_sales".

    Returns:
        Integer identifier for the category.
    """

    return get_category_id(category_name)


@_make_tool
def get_rental_amount_thousands_tool(year_id: int, category_id: int) -> int:  # noqa: D401
    """Fetch the rental amount (in thousands of USD) for *(year_id, category_id)*.

    Args:
        year_id: Surrogate identifier for the fiscal year (see ``get_year_id_tool``).
        category_id: Identifier for the rental category (see ``get_category_id_tool``).

    Returns:
        Rental amount expressed in **thousands of dollars**.
    """

    return get_rental_amount_thousands(year_id, category_id)


@_make_tool
def convert_thousands_to_dollars_tool(amount_thousands: int) -> int:  # noqa: D401
    """Convert an amount from *thousands of dollars* to whole dollars.

    Args:
        amount_thousands: Value in thousands (e.g., 8_482).

    Returns:
        Same value in whole dollars (e.g., 8_482_000).
    """

    return convert_thousands_to_dollars(amount_thousands)


@_make_tool
def add_numbers_tool(a: int, b: int) -> int:  # noqa: D401
    """Return the arithmetic sum ``a + b``.

    Args:
        a: First addend.
        b: Second addend.

    Returns:
        The sum of *a* and *b*.
    """

    return add_numbers(a, b)

###############################################################################
# Supplementary / exploratory tools – not needed for the optimal plan
###############################################################################


@_make_tool
def list_all_rental_categories_tool() -> List[str]:  # noqa: D401
    """List every rental category present in the database.

    Returns:
        Alphabetically-sorted list of category names.
    """

    return list_all_rental_categories()


@_make_tool
def list_available_years_tool() -> List[int]:  # noqa: D401
    """Return all calendar years that exist in the fiscal_years table.

    Returns:
        Sorted list of four-digit calendar years.
    """

    return list_available_years()


@_make_tool
def get_fixed_base_rent_thousands_tool(year: int) -> int:  # noqa: D401
    """(Distraction) Fetch the *fixed_base_rent* amount for the supplied **year**.

    Args:
        year: Calendar year.

    Returns:
        Fixed-base rent in thousands of dollars for the year.
    """

    return get_fixed_base_rent_thousands(year)

###############################################################################
# Public list imported by agent_runner.py
###############################################################################

TOOLS = [
    get_year_id_tool,
    get_category_id_tool,
    get_rental_amount_thousands_tool,
    convert_thousands_to_dollars_tool,
    add_numbers_tool,
    list_all_rental_categories_tool,
    list_available_years_tool,
    get_fixed_base_rent_thousands_tool,
]