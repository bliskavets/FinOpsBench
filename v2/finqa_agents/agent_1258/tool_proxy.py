from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the *smolagents* compatible wrappers around the low-level helper
functions defined in ``tools_augmented.py``.

The surrounding evaluation harness (``agent_runner.py``) simply imports
``TOOLS`` from this module and passes that list straight to
``smolagents.ToolCallingAgent``.  Therefore we must
    1. Import the domain functions from ``tools_augmented.py``.
    2. Decorate thin wrapper functions with ``@_make_tool`` so that
       *smolagents* can introspect their signatures & doc-strings.
    3. Collect the decorated callables into the public ``TOOLS`` list.

If the user executes this code outside of the official grading
environment and *smolagents* is not installed, we fall back to a **noop**
implementation of the decorator so that the import does not crash.  This
makes the module importable even without the real library, albeit with
no LLM capabilities.
"""

from typing import List

# ---------------------------------------------------------------------------
# Optional import – fall back to a dummy decorator when smolagents is absent
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – local dev convenience

    def _make_tool(fn=None, **_kwargs):  # type: ignore
        """No-op replacement so that the module still imports."""

        if fn is None:  # called with optional args
            def _decorator(f):  # noqa: D401 – nested helper
                return f
            return _decorator
        return fn

# ---------------------------------------------------------------------------
# Import the **real** business-logic helpers that touch the SQLite DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_line_items,
    list_business_segments,
    get_line_item_total,
    get_segment_allocations,
    sum_segment_allocations,
    calculate_year_over_year_change,
    interpret_working_capital_change,
)

###############################################################################
# Wrapped functions (1-to-1 proxies)                                          #
###############################################################################


@_make_tool
def list_available_line_items_tool() -> List[str]:  # type: ignore[valid-type]
    """Return all balance-sheet line-item names sorted alphabetically.

    Returns:
        A list of line-item strings.
    """

    return list_available_line_items()


@_make_tool
def list_business_segments_tool() -> List[str]:  # type: ignore[valid-type]
    """Return every business segment present in the database.

    Returns:
        A list of segment names such as ``"Americas"`` or ``"EMEA"``.
    """

    return list_business_segments()


@_make_tool
def get_line_item_total_tool(line_item: str, year: int) -> int:
    """Fetch the consolidated amount for ``line_item`` in ``year``.

    Args:
        line_item: Name of the balance-sheet line item (e.g., *Receivables*).
        year: Fiscal year (e.g., ``2015``).

    Returns:
        The reported value in **millions** of USD.
    """

    return get_line_item_total(line_item, year)


@_make_tool
def get_segment_allocations_tool(line_item: str, year: int) -> str:
    """Return JSON breakdown of ``line_item`` across business segments.

    Args:
        line_item: Balance-sheet line-item name.
        year: Fiscal year.

    Returns:
        JSON string – list of objects with keys ``segment`` and ``amount``.
    """

    return get_segment_allocations(line_item, year)


@_make_tool
def sum_segment_allocations_tool(segment_allocations_json: str) -> int:
    """Sum the amounts embedded in ``segment_allocations_json``.

    Args:
        segment_allocations_json: JSON produced by
            ``get_segment_allocations_tool``.

    Returns:
        Total value in millions of USD.
    """

    return sum_segment_allocations(segment_allocations_json)


@_make_tool
def calculate_year_over_year_change_tool(
    line_item: str, base_year: int, comparison_year: int
) -> int:
    """Compute ``(amount in comparison_year) – (amount in base_year)``.

    Args:
        line_item: Balance-sheet line item (e.g., *Receivables*).
        base_year: Earlier year (e.g., ``2014``).
        comparison_year: Later year (e.g., ``2015``).

    Returns:
        Signed difference, in millions of USD.
    """

    return calculate_year_over_year_change(line_item, base_year, comparison_year)


@_make_tool
def interpret_working_capital_change_tool(line_item: str, change: int) -> int:
    """Translate a working-capital change into its CFO impact.

    Args:
        line_item: Working-capital line item (e.g., *Receivables*).
        change: Year-over-year change computed earlier (in millions USD).

    Returns:
        Cash-flow impact (in millions USD).  For *Receivables* and
        *Inventory*, the CFO impact equals **‐change**.
    """

    return interpret_working_capital_change(line_item, change)


###############################################################################
# Public list consumed by agent_runner.py                                     #
###############################################################################

TOOLS = [
    list_available_line_items_tool,
    list_business_segments_tool,
    get_line_item_total_tool,
    get_segment_allocations_tool,
    sum_segment_allocations_tool,
    calculate_year_over_year_change_tool,
    interpret_working_capital_change_tool,
]
