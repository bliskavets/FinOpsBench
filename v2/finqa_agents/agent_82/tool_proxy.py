from __future__ import annotations

"""tool_proxy.py
Expose the full *augmented* finance-domain toolset to HuggingFace **smolagents**.

The agent_runner.py script expects a module-level variable `TOOLS` that contains
callable objects decorated with `@_make_tool` (the decorator supplied by
`smolagents`).  Each wrapper below simply forwards to its counterpart function
implemented in *tools_augmented.py* while providing a clean, JSON-schema
compatible signature & docstring for the LLM.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_metric_codes,
    get_metric_id_by_code,
    get_metric_description,
    fetch_yearly_value,
    fetch_quarterly_value,
    compute_decrease,
    compute_percentage_change,
)

###############################################################################
#  Wrappers – converted to smolagents Tool objects via @_make_tool decorator  #
###############################################################################


@_make_tool
def list_all_metric_codes_tool() -> List[str]:  # noqa: D401 – imperative form acceptable
    """Return every metric code stored in the synthetic finance database.

    Returns:
        List[str]: Alphabetically sorted metric-code strings.
    """

    return list_all_metric_codes()


@_make_tool
def get_metric_id_by_code_tool(metric_code: str) -> int:  # noqa: D401
    """Translate a *metric_code* into its internal numeric ID.

    Args:
        metric_code: Example – "pension_expense_including_special_items".

    Returns:
        The primary-key integer used in the DB.
    """

    return get_metric_id_by_code(metric_code)


@_make_tool
def get_metric_description_tool(metric_code: str) -> str:
    """Fetch the human-readable description associated with `metric_code`.

    Args:
        metric_code: Short code identifying the metric.

    Returns:
        Full description text as stored in the DB.
    """

    return get_metric_description(metric_code)


@_make_tool
def fetch_yearly_value_tool(metric_id: int, year: int) -> float:
    """Retrieve the *annual* value for `metric_id` in the specified fiscal year.

    Args:
        metric_id: Internal numeric identifier for the metric.
        year: Fiscal year of interest (e.g., 2019).

    Returns:
        Numeric value recorded in the database.
    """

    return fetch_yearly_value(metric_id, year)


@_make_tool
def fetch_quarterly_value_tool(metric_code: str, year: int, quarter: int) -> float:
    """Return the quarterly figure for a metric.

    Args:
        metric_code: Human-readable metric code.
        year: Fiscal year (e.g., 2019).
        quarter: Quarter number (1-4).

    Returns:
        Numeric value for that quarter.
    """

    return fetch_quarterly_value(metric_code, year, quarter)


@_make_tool
def compute_decrease_tool(prior_year_amount: float, later_year_amount: float) -> float:
    """Compute *prior − later* rounded to one decimal place.

    Args:
        prior_year_amount: Value for the earlier year.
        later_year_amount: Value for the later year.

    Returns:
        Decrease amount (positive if the value fell).
    """

    return compute_decrease(prior_year_amount, later_year_amount)


@_make_tool
def compute_percentage_change_tool(prior_year_amount: float, later_year_amount: float) -> float:
    """Return the percentage change from `prior_year_amount` to `later_year_amount`.

    Args:
        prior_year_amount: Earlier year value.
        later_year_amount: Later year value.

    Returns:
        Percent change (negative indicates a decrease).
    """

    return compute_percentage_change(prior_year_amount, later_year_amount)


###############################################################################
#  Aggregate list expected by agent_runner.py                                 #
###############################################################################

TOOLS = [
    list_all_metric_codes_tool,
    get_metric_id_by_code_tool,
    get_metric_description_tool,
    fetch_yearly_value_tool,
    fetch_quarterly_value_tool,
    compute_decrease_tool,
    compute_percentage_change_tool,
]
