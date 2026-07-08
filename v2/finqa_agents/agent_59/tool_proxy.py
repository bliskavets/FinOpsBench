from __future__ import annotations

"""tool_proxy.py
This module exposes the augmented-finance helper functions contained in
*tools_augmented.py* as *smolagents* ``Tool`` objects so that they can be
invoked by an LLM-driven ``ToolCallingAgent``.  Every public helper is wrapped
with the ``@_make_tool`` decorator which converts the plain Python callable to
an object that carries an OpenAI-functions-style JSON schema automatically
inferred from the Google-style docstring.

The list named ``TOOLS`` is what *agent_runner.py* imports and hands to the
agent.  Keep this list in sync with the wrappers defined below.
"""

from typing import List

from tools_augmented import (
    get_minimum_commitment_amount_for_year,
    get_total_minimum_sponsorship_commitments,
    calculate_percentage_whole,
    list_year_labels,
    get_commitment_types,
    get_commitment_amount_by_type,
    get_marketing_categories,
    get_bonus_commitment_amount_for_year,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools – required for the correct reasoning chain
###############################################################################


@_make_tool
def get_minimum_commitment_amount_for_year_tool(year_label: str) -> int:  # noqa: D401
    """Return the *minimum* sponsorship/marketing commitment for ``year_label``.

    Args:
        year_label: The row label that identifies the year exactly as stored in
            the dataset (e.g. "2018" or "2022 and thereafter").

    Returns:
        The contractually guaranteed minimum payment amount expressed in whole
        U.S. dollars.
    """

    return get_minimum_commitment_amount_for_year(year_label)


@_make_tool
def get_total_minimum_sponsorship_commitments_tool() -> int:  # noqa: D401
    """Return the aggregate of all *minimum* sponsorship/marketing commitments.

    Returns:
        The sum of every row whose ``commitment_type`` is "minimum", expressed
        in whole U.S. dollars.
    """

    return get_total_minimum_sponsorship_commitments()


@_make_tool
def calculate_percentage_whole_tool(numerator: int, denominator: int) -> str:  # noqa: D401
    """Convert a ratio to a rounded, whole-number percentage string.

    Args:
        numerator: The part of the ratio (e.g. the 2018 minimum commitment).
        denominator: The whole of the ratio (e.g. the total of all minimum
            commitments).

    Returns:
        A string such as "12%" representing ``numerator / denominator`` rounded
        to the nearest integer percentage.
    """

    return calculate_percentage_whole(numerator, denominator)

###############################################################################
# Supplementary / distraction tools – exposed for completeness
###############################################################################


@_make_tool
def list_year_labels_tool() -> List[str]:  # noqa: D401
    """Return every distinct year label present in the dataset (sorted).

    Returns:
        A sorted list of year-label strings.
    """

    return list_year_labels()


@_make_tool
def get_commitment_types_tool() -> List[str]:  # noqa: D401
    """Return all distinct ``commitment_type`` values stored in the database.

    Returns:
        A list of commitment-type strings such as ["bonus", "minimum", "royalty"].
    """

    return get_commitment_types()


@_make_tool
def get_commitment_amount_by_type_tool(year_label: str, commitment_type: str) -> int:  # noqa: D401
    """Generic accessor for a ``year_label`` & ``commitment_type`` pair.

    Args:
        year_label: The year label to query (e.g. "2019").
        commitment_type: The commitment type to query (e.g. "bonus", "minimum").

    Returns:
        The commitment amount in whole U.S. dollars for the specified
        ``year_label`` and ``commitment_type``.
    """

    return get_commitment_amount_by_type(year_label, commitment_type)


@_make_tool
def get_marketing_categories_tool() -> List[str]:  # noqa: D401
    """Return marketing categories tracked in the database (irrelevant helper).

    Returns:
        A list of category names stored in the ``marketing_categories`` table.
    """

    return get_marketing_categories()


@_make_tool
def get_bonus_commitment_amount_for_year_tool(year_label: str) -> int:  # noqa: D401
    """Return the *bonus* commitment amount for a given ``year_label``.

    Args:
        year_label: The year label to query (e.g. "2018").

    Returns:
        The bonus commitment amount in whole U.S. dollars (returns 0 if the
        dataset contains no bonus amount for that year).
    """

    return get_bonus_commitment_amount_for_year(year_label)

###############################################################################
# Public list imported by *agent_runner.py*
###############################################################################

TOOLS = [
    # Core tools
    get_minimum_commitment_amount_for_year_tool,
    get_total_minimum_sponsorship_commitments_tool,
    calculate_percentage_whole_tool,
    # Supplementary / noise
    list_year_labels_tool,
    get_commitment_types_tool,
    get_commitment_amount_by_type_tool,
    get_marketing_categories_tool,
    get_bonus_commitment_amount_for_year_tool,
]
