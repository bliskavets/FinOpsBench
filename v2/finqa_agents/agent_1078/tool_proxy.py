from __future__ import annotations

"""tool_proxy.py – smolagents-compatible wrappers around our domain functions.

This module exposes the same tools that are referenced in the system prompt
and implemented in *tools_augmented.py*, but wrapped with the
`@smolagents.tools.tool` decorator so that the *smolagents* runtime can derive
JSON schemas automatically.  The `agent_runner.py` script simply imports the
`TOOLS` list defined here and feeds it to a `ToolCallingAgent`.
"""

from typing import List, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    calculate_percentage,
    get_commercial_paper_amount,
    get_short_term_borrowing_amount,
    list_entities_with_commercial_paper,
    list_fx_swap_notionals,
    sum_commercial_paper,
)

################################################################################
#                                Core wrappers                                 #
################################################################################


@_make_tool
def get_commercial_paper_amount_tool(report_date: str, entity_name: str) -> float:
    """Return the commercial-paper outstanding (in **billions USD**) for a
    single entity on the specified *report_date*.

    Args:
        report_date: Date in ``YYYY-MM-DD`` format (e.g. ``"2010-12-31"``).
        entity_name: Exact entity name as stored in the DB (e.g. ``"bank"``).
    Returns:
        Outstanding commercial-paper amount (billions USD).
    """

    return get_commercial_paper_amount(report_date, entity_name)


@_make_tool
def list_entities_with_commercial_paper_tool(
    report_date: str, min_amount: float = 0.0
) -> List[str]:
    """List every entity whose commercial-paper outstanding exceeds
    *min_amount*.

    Args:
        report_date: Date in ``YYYY-MM-DD`` format.
        min_amount: Threshold in billions USD.  Defaults to ``0`` ⇒ include all.
    Returns:
        List of entity names meeting the threshold.
    """

    return list_entities_with_commercial_paper(report_date, min_amount)


@_make_tool
def sum_commercial_paper_tool(report_date: str, entity_names: List[str]) -> float:
    """Aggregate commercial-paper outstanding for multiple entities.

    Args:
        report_date: Date in ``YYYY-MM-DD`` format.
        entity_names: List of entity names whose balances should be summed.
    Returns:
        Total outstanding commercial-paper (billions USD).
    """

    return sum_commercial_paper(report_date, entity_names)


@_make_tool
def calculate_percentage_tool(
    part: float, whole: float, rounded: bool = True
) -> Union[str, float]:
    """Utility function to compute ``part / whole * 100``.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).
        rounded: When ``True`` (default) return a human-friendly string such as
            ``"61%"``; otherwise return the raw float.
    Returns:
        Percentage either as a string (rounded) or raw float.
    """

    return calculate_percentage(part, whole, rounded)


################################################################################
#                               Noise wrappers                                 #
################################################################################


@_make_tool
def get_short_term_borrowing_amount_tool(
    report_date: str, entity_name: str, borrowing_type: str
) -> float:
    """Distractor tool: fetch short-term borrowing of a given *borrowing_type*.

    Args:
        report_date: Date in ``YYYY-MM-DD`` format.
        entity_name: Entity to query (e.g. ``"bank"``).
        borrowing_type: Borrowing category (e.g. ``"repo"``).
    Returns:
        Amount in billions USD.
    """

    return get_short_term_borrowing_amount(report_date, entity_name, borrowing_type)


@_make_tool
def list_fx_swap_notionals_tool(report_date: str) -> List[float]:
    """Return notionals (in **billions USD**) of FX swaps outstanding on the
    given *report_date*.

    Args:
        report_date: Date in ``YYYY-MM-DD`` format (e.g. ``"2010-12-31"``).
    Returns:
        A list of notionals (billions USD) for each FX swap outstanding on that
        date.
    """

    return list_fx_swap_notionals(report_date)


################################################################################
# Public tool list – imported by agent_runner.py                               #
################################################################################

TOOLS = [
    get_commercial_paper_amount_tool,
    list_entities_with_commercial_paper_tool,
    sum_commercial_paper_tool,
    calculate_percentage_tool,
    get_short_term_borrowing_amount_tool,
    list_fx_swap_notionals_tool,
]
