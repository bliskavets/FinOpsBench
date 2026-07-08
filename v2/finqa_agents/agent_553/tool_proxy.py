from __future__ import annotations

"""tool_proxy.py

This module exposes the domain-specific helper functions contained in
``tools_augmented.py`` as *smolagents*-compatible tools.  Every wrapper is
identical in signature to its underlying function – it simply forwards the
call after enriching the docstring so that **smolagents** can automatically
build the JSON schema for each tool.

The list ``TOOLS`` is imported by ``agent_runner.py``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_event_losses,
    sum_values,
    get_annual_pre_tax_loss,
    compute_ratio,
    list_event_names,
    get_financial_metric,
)

###############################################################################
# Tool wrappers                                                               #
###############################################################################


@_make_tool
def get_event_losses_tool(year: int) -> List[float]:
    """Return the list of **per-event** pre-tax catastrophe losses for *year*.

    Args:
        year (int): Calendar year of interest (e.g., ``2014``).

    Returns:
        List[float]: A list of loss amounts (USD millions) for every
            qualifying catastrophe event that occurred in *year*.
    """

    return get_event_losses(year)


@_make_tool
def sum_values_tool(values: List[float], precision: int = 2) -> float:  # noqa: D401
    """Return the arithmetic **sum** of *values* rounded to *precision* decimals.

    Args:
        values (List[float]): Numeric values to be added together.
        precision (int, optional): Number of decimal places to round the sum
            to. Defaults to ``2``.

    Returns:
        float: The rounded sum of *values*.
    """

    return sum_values(values, precision)


@_make_tool
def get_annual_pre_tax_loss_tool(year: int) -> float:
    """Return the *aggregate* pre-tax catastrophe loss for *year*.

    Args:
        year (int): Calendar year (e.g., ``2013``).

    Returns:
        float: Total pre-tax catastrophe loss for the specified year
            (USD millions).
    """

    return get_annual_pre_tax_loss(year)


@_make_tool
def compute_ratio_tool(
    numerator: float,
    denominator: float,
    precision: int = 2,
) -> float:
    """Compute *(numerator ÷ denominator)* rounded to *precision* decimals.

    Args:
        numerator (float): Numerator value.
        denominator (float): Denominator value (must be non-zero).
        precision (int, optional): Number of decimal places to round the
            result to. Defaults to ``2``.

    Returns:
        float: The rounded ratio.
    """

    return compute_ratio(numerator, denominator, precision)


# ---------------------------- supplementary / noise -------------------------


@_make_tool
def list_event_names_tool(year: int) -> List[str]:
    """Return the descriptive names of catastrophe events in *year*.

    Args:
        year (int): Calendar year (e.g., ``2012``).

    Returns:
        List[str]: Event names, ordered by internal event id.
    """

    return list_event_names(year)


@_make_tool
def get_financial_metric_tool(year: int, metric: str) -> float:
    """Fetch a miscellaneous financial *metric* for *year* (decoy helper).

    Args:
        year (int): Calendar year.
        metric (str): Metric name, e.g., ``"net_income"``.

    Returns:
        float: The requested metric’s value (USD millions).
    """

    return get_financial_metric(year, metric)

###############################################################################
# Public list imported by *agent_runner.py*                                   #
###############################################################################

TOOLS = [
    get_event_losses_tool,
    sum_values_tool,
    get_annual_pre_tax_loss_tool,
    compute_ratio_tool,
    # Distractor helpers (not required for optimal plan but exposed anyway)
    list_event_names_tool,
    get_financial_metric_tool,
]
