from __future__ import annotations

"""tool_proxy.py
───────────────────────────────────────────────────────────────────────────────
Expose the high-level finance tools from *tools_augmented.py* so that they can
be consumed by the `smolagents` runtime used inside **agent_runner.py**.

Each function is wrapped with the `@_make_tool` decorator supplied by
`smolagents.tools` which turns a normal Python callable into a
machine-actionable tool specification (complete with argument & return-type
schema) that the LLM can invoke.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_securities_by_classification,
    get_security_valuation,
    aggregate_valuations,
    percentage_change,
    list_all_classifications,
    get_security_ids_with_valuation_above,
)

###############################################################################
#                                  Wrappers                                   #
###############################################################################


@_make_tool
def list_securities_by_classification_tool(classification: str) -> List[Tuple[int, str]]:
    """Return *(security_id, security_name)* pairs for the given *classification*.

    Args:
        classification: Security class such as "HTM", "AFS", etc.
    Returns:
        List of tuples with the security id (int) and name (str).
    """
    return list_securities_by_classification(classification)


@_make_tool
def get_security_valuation_tool(security_id: int, as_of_date: str, basis: str) -> float:
    """Fetch the valuation (in millions USD) for one security on a given date.

    Args:
        security_id: Numeric id of the security.
        as_of_date: ISO date (YYYY-MM-DD).
        basis: Measurement basis – "cost" or "fair".
    Returns:
        Valuation amount in millions of USD.
    """
    return get_security_valuation(security_id, as_of_date, basis)


@_make_tool
def aggregate_valuations_tool(amounts: List[float]) -> float:
    """Sum a list of amounts and round to one decimal place.

    Args:
        amounts: List of numeric values in millions USD.
    Returns:
        Aggregate amount, rounded to one decimal place.
    """
    return aggregate_valuations(amounts)


@_make_tool
def percentage_change_tool(original_value: float, new_value: float) -> float:
    """Compute percentage change from *original_value* to *new_value*.

    Args:
        original_value: Starting value.
        new_value: Ending value.
    Returns:
        Percentage change rounded to one decimal place.
    """
    return percentage_change(original_value, new_value)


@_make_tool
def list_all_classifications_tool() -> List[str]:
    """Return every unique security classification present in the DB."""
    return list_all_classifications()


@_make_tool
def get_security_ids_with_valuation_above_tool(threshold: float, basis: str = "fair") -> List[int]:
    """List security IDs whose valuation on *basis* exceeds *threshold*.

    Args:
        threshold: Threshold amount in millions USD.
        basis: "cost" or "fair" (default "fair").
    Returns:
        List of security ids.
    """
    return get_security_ids_with_valuation_above(threshold, basis)

###############################################################################
#                                Tool registry                                #
###############################################################################

TOOLS = [
    list_securities_by_classification_tool,
    get_security_valuation_tool,
    aggregate_valuations_tool,
    percentage_change_tool,
    list_all_classifications_tool,
    get_security_ids_with_valuation_above_tool,
]
