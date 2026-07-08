from __future__ import annotations

"""tool_proxy.py – exposes the domain helpers from *tools_augmented.py* as
smolagents-compatible tools.

The *agent_runner.py* script simply performs

    from tool_proxy import TOOLS

and forwards this list to `ToolCallingAgent`.  Therefore this file must:

1. Import the domain-specific helper functions implemented in *tools_augmented.py*.
2. Wrap each helper with the `@tool` decorator provided by *smolagents* so that
   they acquire an OpenAI-function-calling JSON schema.
3. Export a list called `TOOLS` containing **only** the decorated callables.

The most recent traceback indicated that *smolagents* could not parse the
argument documentation in the docstrings.  The library supports **Google-style**
or **NumPy-style** docstrings, but it is strict: every parameter appearing in
the signature must be documented.  The previous version used a NumPy header
("Parameters"), which apparently wasn’t parsed correctly.  We now switch to a
canonical **Google-style** format to satisfy the parser.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_business_segments,
    get_primary_segment,
    get_year_end_balance,
    get_allowance_movements_summary,
    calculate_percentage_change,
    get_note_for_year,
)

###############################################################################
# Core tools
###############################################################################


@_make_tool
def list_business_segments_tool() -> List[str]:
    """Return all distinct business-segment identifiers.

    Returns:
        List[str]: A list of segment identifiers sorted alphabetically.
    """

    return list_business_segments()


@_make_tool
def get_primary_segment_tool() -> str:
    """Return the company’s primary reporting segment.

    Returns:
        str: Identifier of the primary segment (e.g. "consolidated").
    """

    return get_primary_segment()


@_make_tool
def get_year_end_balance_tool(segment: str, year: int) -> int:
    """Return the valuation-allowance balance at fiscal year-end.

    Args:
        segment (str): Business-segment identifier (for example, "consolidated").
        year (int): Four-digit fiscal year (e.g. 2013).

    Returns:
        int: Year-end valuation-allowance balance expressed in whole USD.
    """

    return get_year_end_balance(segment, year)


@_make_tool
def get_allowance_movements_summary_tool(segment: str, year: int) -> Tuple[int, int, int]:
    """Return total increases, decreases, and the net change for a given year.

    Args:
        segment (str): Business-segment identifier.
        year (int): Fiscal year of interest.

    Returns:
        Tuple[int, int, int]:
            A three-tuple ``(total_increases, total_decreases, net_change)``, all
            expressed in whole USD.
    """

    return get_allowance_movements_summary(segment, year)


@_make_tool
def calculate_percentage_change_tool(old_value: int, new_value: int) -> str:
    """Calculate percentage change from *old_value* to *new_value*.

    Args:
        old_value (int): Starting numeric amount.
        new_value (int): Ending numeric amount.

    Returns:
        str: Percentage change, rounded to two decimal places, formatted with
            sign and trailing "%" (e.g. "-30.54%" or "+12.00%").
    """

    return calculate_percentage_change(old_value, new_value)


@_make_tool
def get_note_for_year_tool(year: int) -> str:
    """Retrieve a random disclosure note for *year* (mainly for distraction).

    Args:
        year (int): Fiscal year whose notes should be queried.

    Returns:
        str: One random note from the notes table, or an empty string if none exist.
    """

    return get_note_for_year(year)

###############################################################################
# Public export expected by *agent_runner.py*
###############################################################################

TOOLS = [
    list_business_segments_tool,
    get_primary_segment_tool,
    get_year_end_balance_tool,
    get_allowance_movements_summary_tool,
    calculate_percentage_change_tool,
    get_note_for_year_tool,
]

__all__ = ["TOOLS"]
