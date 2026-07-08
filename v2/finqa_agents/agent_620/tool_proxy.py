from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions contained in *tools_augmented.py* as JSON-schema
compatible smolagents tools.

Each wrapper is decorated with ``@_make_tool`` which transforms the callable
into a specification that the **smolagents** runtime can pass to an OpenAI
function-calling model.  The only requirement for successful conversion is a
fully-specified *Google-style* docstring – i.e. every argument **must** be
listed under an ``Args:`` section.  The initial attempt omitted a few argument
entries, which triggered a ``DocstringParsingException``.  The docstrings below
have therefore been expanded so the schema generator can succeed.

The exported value ``TOOLS`` is the list that *agent_runner.py* imports.
"""

from typing import Any, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_cash_flow_categories,
    get_cash_flow_amount,
    get_category_description,
    compute_total_cash_flow,
    sum_cash_flows,
    calculate_net_change_in_cash,
    get_yearly_adjustment_notes,
)

###############################################################################
# Wrapper helpers – thin layer adding schema-friendly docstrings               #
###############################################################################


@_make_tool
def list_cash_flow_categories_tool(core_only: bool = False) -> List[str]:
    """Return the list of cash-flow category *codes*.

    Args:
        core_only: When ``True`` only the three primary statement categories –
            ``operating``, ``investing`` and ``financing`` – are returned.
            When ``False`` (default) the complete set, including distractors
            such as ``tax`` or ``dividends``, is produced.

    Returns:
        Alphabetically-sorted list of category codes.
    """

    return list_cash_flow_categories(core_only=core_only)


@_make_tool
def get_cash_flow_amount_tool(year: int, category_code: str) -> int:
    """Return the signed cash-flow amount for a single year / category.

    Args:
        year: Fiscal year of interest, e.g. ``2004``.
        category_code: Category code obtained from
            :pyfunc:`list_cash_flow_categories_tool`, e.g. ``"operating"``.

    Returns:
        Signed amount expressed in *USD millions*.
    """

    return get_cash_flow_amount(year, category_code)


@_make_tool
def get_category_description_tool(category_code: str) -> str:
    """Return the human-readable description for a cash-flow category.

    Args:
        category_code: Code such as ``"investing"`` or ``"tax"``.

    Returns:
        Descriptive label stored in the database, e.g.
        ``"Net cash used for investing activities"``.
    """

    return get_category_description(category_code)


@_make_tool
def compute_total_cash_flow_tool(year: int) -> int:
    """Sum *all* categories (core + non-core) for the specified fiscal year.

    Args:
        year: Fiscal year, e.g. ``2004``.

    Returns:
        Aggregate signed cash-flow (USD millions) across every category.
    """

    return compute_total_cash_flow(year)


@_make_tool
def sum_cash_flows_tool(year: int, category_codes: List[str]) -> int:
    """Add together the amounts for an explicit subset of categories.

    Args:
        year: Fiscal year to sum, e.g. ``2004``.
        category_codes: List of category codes to include in the sum – for
            example ``["operating", "investing"]``.

    Returns:
        Sum of the requested cash-flow rows (USD millions).
    """

    return sum_cash_flows(year, category_codes)


@_make_tool
def calculate_net_change_in_cash_tool(year: int) -> int:
    """Return **net change in cash** for the specified year.

    The figure is computed as ``operating + investing + financing``.

    Args:
        year: Fiscal year, e.g. ``2004``.

    Returns:
        Net change in cash (USD millions).
    """

    return calculate_net_change_in_cash(year)


@_make_tool
def get_yearly_adjustment_notes_tool(year: int) -> List[Any]:
    """Retrieve miscellaneous adjustment notes and their impact for a year.

    Args:
        year: Fiscal year, e.g. ``2004``.

    Returns:
        List of tuples ``(note: str, impact: int)`` describing each adjustment.
    """

    return get_yearly_adjustment_notes(year)


###############################################################################
# Public export expected by *agent_runner.py*                                  #
###############################################################################

TOOLS = [
    list_cash_flow_categories_tool,
    get_cash_flow_amount_tool,
    get_category_description_tool,
    compute_total_cash_flow_tool,
    sum_cash_flows_tool,
    calculate_net_change_in_cash_tool,
    get_yearly_adjustment_notes_tool,
]