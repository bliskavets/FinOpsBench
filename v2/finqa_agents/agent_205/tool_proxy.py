from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the helper functions from ``tools_augmented.py`` as *smolagents*
callable tools.  Each helper is wrapped with the ``@tool`` decorator and then
collected in the global ``TOOLS`` list that ``agent_runner.py`` imports.

All business logic stays in *tools_augmented.py* – here we only adapt the
functions so that *smolagents* can generate an OpenAI-compatible JSON schema
for every tool.  Therefore *every* argument appearing in a function signature
must be documented in its docstring (otherwise the library raises an error).
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_fiscal_period_labels,
    list_award_type_names,
    get_fair_value,
    sum_fair_values,
    calculate_percentage_change,
    get_total_stock_option_value,
    count_noise_transactions,
)

###############################################################################
# Core tools (required for the optimal reasoning path)                        #
###############################################################################


@_make_tool
def list_fiscal_period_labels_tool() -> List[str]:
    """Return the labels for every fiscal period stored in the finance DB.

    Args:
    Returns:
        A list of fiscal-period label strings (e.g. ``["2015", "2016_transition", "2017"]``).
    """

    return list_fiscal_period_labels()


@_make_tool
def list_award_type_names_tool() -> List[str]:
    """Return the names of all award types stored in the finance DB.

    Args:
    Returns:
        A list of award-type name strings (e.g. ``["restricted stock", "performance units"]``).
    """

    return list_award_type_names()


@_make_tool
def get_fair_value_tool(period_label: str, award_type_name: str) -> float:
    """Return the fair-value (in millions USD) for a period/award combination.

    Args:
        period_label: Fiscal-period label (e.g. ``"2017"``).
        award_type_name: Award-type name (e.g. ``"restricted stock"``).

    Returns:
        Fair-value expressed in millions of US dollars.
    """

    return get_fair_value(period_label, award_type_name)


@_make_tool
def sum_fair_values_tool(period_label: str, award_type_names: List[str]) -> float:
    """Return the total fair value for *award_type_names* within *period_label*.

    Args:
        period_label: Fiscal-period label (e.g. ``"2017"``).
        award_type_names: List of award-type names to aggregate.

    Returns:
        Sum of the requested fair-value figures (in millions USD).
    """

    return sum_fair_values(period_label, award_type_names)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> str:
    """Calculate percentage change from *old_value* to *new_value* and round.

    Args:
        new_value: Numerator value.
        old_value: Denominator value.

    Returns:
        Percentage change rounded to the nearest whole percent and rendered as
        a string with a trailing "%" sign (e.g. ``"69%"``, ``"-12%"``).
    """

    return calculate_percentage_change(new_value, old_value)

###############################################################################
# Supplementary / distraction tools – not needed for the correct answer       #
###############################################################################


@_make_tool
def get_total_stock_option_value_tool(period_label: str) -> float:
    """Return the fair value (in millions USD) of *stock-option* awards.

    Args:
        period_label: The label of the fiscal period for which the figure is
            requested (e.g. ``"2017"``).

    Returns:
        Fair-value of stock-option awards expressed in millions of US dollars.
    """

    return get_total_stock_option_value(period_label)


@_make_tool
def count_noise_transactions_tool() -> int:
    """Return the number of rows in the irrelevant *noise_transactions* table.

    Args:
    Returns:
        Integer count of rows present in the *noise_transactions* table.  This
        metric is useless for the primary task and exists solely as a
        distraction.
    """

    return count_noise_transactions()

###############################################################################
# Register every tool wrapper                                                 #
###############################################################################

TOOLS = [
    list_fiscal_period_labels_tool,
    list_award_type_names_tool,
    get_fair_value_tool,
    sum_fair_values_tool,
    calculate_percentage_change_tool,
    get_total_stock_option_value_tool,  # distractor
    count_noise_transactions_tool,      # distractor
]
