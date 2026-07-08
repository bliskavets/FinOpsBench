from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
This module exposes *wrapper* functions – each decorated with
`@smolagents.tools.tool` – that adapt the raw helper functions in
`tools_augmented.py` so they can be consumed by HuggingFace’s *smolagents*
`ToolCallingAgent`.

Only the wrappers (and the compiled ``TOOLS`` list) are imported by
`agent_runner.py`.  No other side-effects occur in this file.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# Domain-specific helpers ----------------------------------------------------
from tools_augmented import (
    find_metric_id_by_alias,
    list_aliases_for_metric,
    get_metric_amount,
    subtract,
    percentage_change,
    list_noisy_descriptions,
    get_noisy_value,
)

###############################################################################
# Wrapper functions – each one becomes a callable *smolagents* tool           #
###############################################################################


@_make_tool
def find_metric_id_by_alias_tool(alias: str) -> int:  # noqa: D401
    """Resolve a textual accounting line-item *alias* to its internal ID.

    Args:
        alias: Any case-insensitive alias or canonical name such as
               "Investment Income (Loss) Net".

    Returns:
        The integer ``metric_id`` that uniquely identifies the metric in the
        SQLite database.
    """

    return find_metric_id_by_alias(alias)


@_make_tool
def list_aliases_for_metric_tool(metric_id: int) -> List[str]:  # noqa: D401
    """Return every textual alias associated with *metric_id*.

    Args:
        metric_id: Identifier obtained via ``find_metric_id_by_alias_tool``.

    Returns:
        A list of alias strings.
    """

    return list_aliases_for_metric(metric_id)


@_make_tool
def get_metric_amount_tool(year: int, metric_id: int) -> float:  # noqa: D401
    """Fetch the reported amount (in millions) for the (*year*, *metric_id*) pair.

    Args:
        year: Fiscal year (e.g., 2008).
        metric_id: The metric identifier obtained earlier.

    Returns:
        Numeric value (float, in USD millions).
    """

    return get_metric_amount(year, metric_id)


@_make_tool
def subtract_tool(minuend: float, subtrahend: float) -> float:  # noqa: D401
    """Return *minuend – subtrahend*.

    Args:
        minuend: Number from which another number will be subtracted.
        subtrahend: Number to subtract.

    Returns:
        The arithmetic difference.
    """

    return subtract(minuend, subtrahend)


@_make_tool
def percentage_change_tool(new_value: float, old_value: float) -> float:  # noqa: D401
    """Compute the signed percentage change from *old_value* to *new_value*.

    Args:
        new_value: The new figure.
        old_value: The base figure.

    Returns:
        Percentage change expressed as a float.
    """

    return percentage_change(new_value, old_value)


# ---------------------------------------------------------------------------
# Distractor / supplementary tools (not required for the optimal reasoning)  
# ---------------------------------------------------------------------------


@_make_tool
def list_noisy_descriptions_tool() -> List[str]:  # noqa: D401
    """List the meaningless descriptions stored in the *noisy_numbers* table.

    Returns:
        A list of descriptive strings (pure distraction).
    """

    return list_noisy_descriptions()


@_make_tool
def get_noisy_value_tool(description: str) -> float:  # noqa: D401
    """Retrieve a bogus numeric value attached to *description*.

    Args:
        description: One of the strings returned by
                      ``list_noisy_descriptions_tool``.

    Returns:
        A floating-point number irrelevant to the primary task.
    """

    return get_noisy_value(description)


###############################################################################
# Public list of tools expected by `agent_runner.py`                           #
###############################################################################

TOOLS = [
    find_metric_id_by_alias_tool,
    list_aliases_for_metric_tool,
    get_metric_amount_tool,
    subtract_tool,
    percentage_change_tool,
    list_noisy_descriptions_tool,
    get_noisy_value_tool,
]
