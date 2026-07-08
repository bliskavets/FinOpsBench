"""tool_proxy.py

Expose the augmented finance-database helper functions as HuggingFace
*smolagents* tools so that `agent_runner.py` can wire them into a
`ToolCallingAgent`.

The module performs only light glue-code duties:
  • imports the pure-python helper functions from ``tools_augmented``;
  • wraps each helper with the ``@tool`` decorator from *smolagents*,
    providing fully-qualified docstrings so that JSON-schema generation
    succeeds;
  • exports the list variable ``TOOLS`` holding the resulting Tool
    objects – this is what `agent_runner.py` imports.
"""
from __future__ import annotations

from typing import List

from tools_augmented import (
    find_property_ids_by_name as _find_property_ids_by_name,
    get_latest_interest_percent as _get_latest_interest_percent,
    get_valuation_by_type as _get_valuation_by_type,
    convert_percent_to_fraction as _convert_percent_to_fraction,
    convert_millions_to_dollars as _convert_millions_to_dollars,
    multiply_values as _multiply_values,
    # Distractor helpers -------------------------------------------------
    list_properties_in_city as _list_properties_in_city,
    get_tax_assessed_value as _get_tax_assessed_value,
    get_outstanding_mortgage_balance as _get_outstanding_mortgage_balance,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Core task-relevant tools                                                    #
###############################################################################


@_make_tool
def find_property_ids_by_name(name_substring: str) -> List[int]:
    """Return *property_id* values whose name contains the given substring.

    Args:
        name_substring: Case-insensitive fragment to search for within the
            property name (e.g. "fifth avenue").

    Returns:
        A list of integer IDs; the list is empty if no property matches.
    """
    return _find_property_ids_by_name(name_substring)


@_make_tool
def get_latest_interest_percent(property_id: int) -> float:
    """Return the most recent percentage economic interest acquired.

    Args:
        property_id: Primary-key identifier returned by
            ``find_property_ids_by_name``.

    Returns:
        The percentage interest (e.g. 49.9) most recently purchased by the
        company.
    """
    return _get_latest_interest_percent(property_id)


@_make_tool
def get_valuation_by_type(property_id: int, valuation_type: str) -> float:
    """Return a valuation amount for a property and valuation category.

    Args:
        property_id: Primary-key identifier of the property.
        valuation_type: Valuation category such as "consolidated_interest".

    Returns:
        The valuation expressed in *millions* of USD.
    """
    return _get_valuation_by_type(property_id, valuation_type)


@_make_tool
def convert_percent_to_fraction(percent: float) -> float:
    """Convert a percentage (e.g. 49.9) to its decimal fraction (0.499).

    Args:
        percent: Numeric percentage value.

    Returns:
        The equivalent decimal fraction.
    """
    return _convert_percent_to_fraction(percent)


@_make_tool
def convert_millions_to_dollars(millions: float) -> float:
    """Convert a monetary figure expressed in millions into plain dollars.

    Args:
        millions: Amount expressed in millions of USD.

    Returns:
        The same amount in individual dollars.
    """
    return _convert_millions_to_dollars(millions)


@_make_tool
def multiply_values(a: float, b: float) -> float:
    """Return the arithmetic product ``a * b``.

    Args:
        a: First operand.
        b: Second operand.

    Returns:
        Product of the two operands.
    """
    return _multiply_values(a, b)

###############################################################################
# Distractor / supplementary tools                                           #
###############################################################################


@_make_tool
def list_properties_in_city(city: str) -> List[str]:
    """List property names located in the specified city (distractor).

    Args:
        city: City name to search for (case-insensitive).

    Returns:
        Alphabetically sorted list of property names situated in *city*.
    """
    return _list_properties_in_city(city)


@_make_tool
def get_tax_assessed_value(property_id: int) -> float:
    """Return the latest *tax_assessed* valuation (in millions of USD).

    Args:
        property_id: Primary-key identifier of the property.

    Returns:
        Tax-assessed valuation expressed in millions of USD.
    """
    return _get_tax_assessed_value(property_id)


@_make_tool
def get_outstanding_mortgage_balance(property_id: int) -> float:
    """Return outstanding mortgage balance (millions USD) – distraction.

    Args:
        property_id: Primary-key identifier of the property.

    Returns:
        The latest outstanding mortgage balance in millions of USD.
    """
    return _get_outstanding_mortgage_balance(property_id)

###############################################################################
# Public list consumed by agent_runner.py                                    #
###############################################################################

TOOLS = [
    # Core tools
    find_property_ids_by_name,
    get_latest_interest_percent,
    get_valuation_by_type,
    convert_percent_to_fraction,
    convert_millions_to_dollars,
    multiply_values,
    # Distractors
    list_properties_in_city,
    get_tax_assessed_value,
    get_outstanding_mortgage_balance,
]
