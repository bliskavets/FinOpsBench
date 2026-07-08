from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions from *tools_augmented.py* as
smolagents-compatible tools so that **agent_runner.py** can import and pass
them to a `ToolCallingAgent`.

Every function is wrapped with the `@tool` decorator shipped with the
`smolagents` package.  The wrappers add the parameter metadata required by
smolagents while delegating the actual logic to the underlying helpers.
"""

from typing import List, Tuple, Union, Optional

# ---------------------------------------------------------------------------
# Third-party import – the decorator that converts callables into tool objects
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Domain logic – real implementation lives here
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_year_descriptor,
    get_commitments_for_year,
    get_all_minimum_commitments,
    sum_amounts,
    calculate_total_minimum_commitments,
    calculate_percentage,
    # Distractors – still exposed, simply to mirror the environment’s API
    list_marketing_channels,
    get_marketing_channel_spend,
    list_commitment_types_for_year,
)

###############################################################################
# Core tools required for the optimal solution
###############################################################################

@_make_tool
def resolve_year_descriptor_tool(descriptor: str) -> int:
    """Return the database *year_id* for a textual descriptor such as "2012".

    Args:
        descriptor (str): Year descriptor (e.g., "2012", "2017 and thereafter").

    Returns:
        int: Surrogate primary-key `year_id` representing the given descriptor.
    """
    return resolve_year_descriptor(descriptor)


@_make_tool
def get_commitments_for_year_tool(year_id: int, commitment_type: Optional[str] = None) -> List[int]:
    """Fetch sponsorship commitment amounts (thousands USD) for a given year.

    Args:
        year_id (int): Internal year identifier from `resolve_year_descriptor_tool`.
        commitment_type (Optional[str]): If provided, filter by commitment type
            (e.g., "minimum", "incentive", "product").  If *None*, all
            commitment rows for the year are returned.

    Returns:
        List[int]: Monetary amounts in *thousands* of U.S. dollars.
    """
    return get_commitments_for_year(year_id, commitment_type)


@_make_tool
def get_all_minimum_commitments_tool() -> List[int]:
    """Return every commitment amount classified as *minimum* across years.

    Returns:
        List[int]: Amounts (thousands USD) tagged as "minimum" commitments.
    """
    return get_all_minimum_commitments()


@_make_tool
def sum_amounts_tool(amounts: List[int]) -> int:
    """Sum a list of integer monetary amounts.

    Args:
        amounts (List[int]): Values expressed in thousands of USD.

    Returns:
        int: Aggregate sum (thousands USD).
    """
    return sum_amounts(amounts)


@_make_tool
def calculate_total_minimum_commitments_tool() -> int:
    """Return the grand total of all *minimum* commitments.

    Returns:
        int: Total (thousands USD) of minimum commitments for all years.
    """
    return calculate_total_minimum_commitments()


@_make_tool
def calculate_percentage_tool(
    numerator: Union[int, float],
    denominator: Union[int, float],
    decimal_places: int = 1,
) -> str:
    """Compute and format a percentage value.

    Args:
        numerator (Union[int, float]): Numerator of the fraction.
        denominator (Union[int, float]): Denominator of the fraction.
        decimal_places (int, optional): Digits to retain after the decimal
            point.  Defaults to **1**.

    Returns:
        str: Percentage string (e.g., "31.2%").
    """
    return calculate_percentage(numerator, denominator, decimal_places)

###############################################################################
# Supplementary / distraction tools – not required but exposed for parity
###############################################################################

@_make_tool
def list_marketing_channels_tool() -> List[Tuple[str, int]]:
    """List marketing channels with their annual spend (thousands USD)."""
    return list_marketing_channels()


@_make_tool
def get_marketing_channel_spend_tool(channel_name: str) -> int:
    """Return the spend for a specified marketing channel.

    Args:
        channel_name (str): Name of the channel (e.g., "TV").

    Returns:
        int: Annual spend in thousands of USD.
    """
    return get_marketing_channel_spend(channel_name)


@_make_tool
def list_commitment_types_for_year_tool(year_descriptor: str) -> List[str]:
    """Return distinct commitment types recorded for the supplied year.

    Args:
        year_descriptor (str): Textual year descriptor (e.g., "2012").

    Returns:
        List[str]: Commitment types present for that year.
    """
    return list_commitment_types_for_year(year_descriptor)

###############################################################################
# The list imported by *agent_runner.py*
###############################################################################

TOOLS = [
    resolve_year_descriptor_tool,
    get_commitments_for_year_tool,
    get_all_minimum_commitments_tool,
    sum_amounts_tool,
    calculate_total_minimum_commitments_tool,
    calculate_percentage_tool,
    # Distractors
    list_marketing_channels_tool,
    get_marketing_channel_spend_tool,
    list_commitment_types_for_year_tool,
]