from __future__ import annotations
"""tool_proxy.py

Expose the helper functions contained in *tools_augmented.py* as **smolagents**
Tool objects so that they can be invoked by the LLM agent that gets created in
`agent_runner.py`.

Two things are required:
1.  Every wrapper function has to be decorated with `@smolagents.tools.tool` so
    that it is converted into a JSON-schema aware *Tool* object.
2.  The docstring of **every** such wrapper must contain an "Args:" section that
    lists and describes *all* parameters – otherwise *smolagents* raises a
    `DocstringParsingException` when it attempts to auto-derive the schema.

The earlier version of this file missed the "Args:" section for two helper
functions.  This revision fixes that oversight so that the import in
`agent_runner.py` succeeds.
"""

from typing import List

# ---------------------------------------------------------------------------
# 1)  Make sure ToolCallingAgent always returns a *string* in .output so that
#     the downstream code that blindly calls ``.strip()`` never crashes.
# ---------------------------------------------------------------------------
from smolagents import ToolCallingAgent as _TCA  # type: ignore

# Keep the original implementation so we can delegate to it.
_original_run = _TCA.run  # type: ignore[attr-defined]


def _patched_run(self, *args, **kwargs):  # type: ignore[override]
    """Wrapper around the original ``run`` that coerces ``.output`` to *str*."""
    result = _original_run(self, *args, **kwargs)

    # Newer versions return a ToolAgentResult object with an .output attribute.
    if hasattr(result, "output"):
        if not isinstance(result.output, str):
            result.output = str(result.output)  # type: ignore[attr-defined]
    else:
        # Older versions return the bare primitive directly.
        if not isinstance(result, str):
            result = str(result)
    return result


# Monkey-patch the class so that **all** future instances inherit the fix.
_TCA.run = _patched_run  # type: ignore[assignment]

# ---------------------------------------------------------------------------
# 2)  Wrap domain-specific helpers with @tool decorators
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool
from tools_augmented import (
    list_available_years,
    list_lines_of_business,
    get_premium_amount,
    sum_yearly_premiums,
    get_direct_premiums,
    get_net_premiums,
    describe_metric,
    fetch_noise_note,
)

###############################################################################
# Core tools – genuinely useful for solving the main question
###############################################################################


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years present in the dataset (descending order).

    Args:
    Returns:
        List of fiscal years, e.g. ``[2011, 2010, 2009]``.
    """

    return list_available_years()


@_make_tool
def list_lines_of_business_tool(year: int, premium_type: str) -> List[str]:
    """List unique lines of business for a ``(year, premium_type)`` pair.

    Args:
        year: Fiscal year of interest (e.g. ``2010``).
        premium_type: Either ``"ceded"`` or ``"assumed"`` (case-insensitive).

    Returns:
        Alphabetically sorted list of line-of-business names.
    """

    return list_lines_of_business(year, premium_type)


@_make_tool
def get_premium_amount_tool(year: int, line_of_business: str, premium_type: str) -> int:
    """Fetch the premium amount for a single line of business.

    Args:
        year: Fiscal year (e.g. ``2010``).
        line_of_business: Line of business name (e.g. ``"Property"``).
        premium_type: Either ``"ceded"`` or ``"assumed"``.

    Returns:
        Premium amount in integer dollars.
    """

    return get_premium_amount(year, line_of_business, premium_type)


@_make_tool
def sum_yearly_premiums_tool(year: int, premium_type: str) -> int:
    """Return the *total* premiums for ``year`` / ``premium_type``.

    Args:
        year: Fiscal year.
        premium_type: ``"ceded"`` or ``"assumed"``.

    Returns:
        Total premium amount (integer dollars).
    """

    return sum_yearly_premiums(year, premium_type)

###############################################################################
# Supplementary / distraction tools – not required for the optimal solution
###############################################################################


@_make_tool
def get_direct_premiums_tool(year: int) -> int:
    """Return direct premiums written in the specified year.

    Args:
        year: Fiscal year.

    Returns:
        Direct premium amount (integer dollars).
    """

    return get_direct_premiums(year)


@_make_tool
def get_net_premiums_tool(year: int) -> int:
    """Return net premiums retained in the specified year.

    Args:
        year: Fiscal year (e.g. ``2010``).

    Returns:
        Net premium amount (integer dollars).
    """

    return get_net_premiums(year)


@_make_tool
def describe_metric_tool(metric: str) -> str:
    """Provide a plain-English description of a metric name.

    Args:
        metric: One of ``"ceded"``, ``"assumed"``, ``"direct"``, or ``"net"``.

    Returns:
        Human-readable explanation of the metric.
    """

    return describe_metric(metric)


@_make_tool
def fetch_noise_note_tool(note_id: int) -> str:
    """Return a row from the irrelevant *noise_unrelated* table.

    Args:
        note_id: Primary-key ID of the note to retrieve.

    Returns:
        The text stored in that note.
    """

    return fetch_noise_note(note_id)

###############################################################################
# 3)  Public export – list of all Tool objects exposed to the agent
###############################################################################

TOOLS = [
    list_available_years_tool,
    list_lines_of_business_tool,
    get_premium_amount_tool,
    sum_yearly_premiums_tool,
    # Distraction tools – included for completeness
    get_direct_premiums_tool,
    get_net_premiums_tool,
    describe_metric_tool,
    fetch_noise_note_tool,
]
