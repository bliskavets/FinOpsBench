from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the *domain* helper functions from ``tools_augmented.py`` as
*smolagents*-compatible tools.

Each helper is wrapped with ``@smolagents.tools.tool`` so that the library can
extract a JSON schema from the function signature **and** the docstring.  To
satisfy the JSON-schema generator every docstring includes:
  • A short description on the first line.
  • An ``Args:`` section that documents **every** parameter by name.
  • A ``Returns:`` section describing the returned value.

The public list ``TOOLS`` – imported by ``agent_runner.py`` – contains all
wrapped callables (including two deliberate *decoys*).
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_fiscal_years,
    filter_years_in_range,
    list_grant_types,
    get_batch_ids,
    get_batch_shares,
    add_integers,
    get_total_shares_any_type,
    get_average_shares_for_year,
)

###############################################################################
# Core tool wrappers                                                          #
###############################################################################

@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return every fiscal year for which the database contains *any* grant.

    Args:
        None

    Returns:
        A sorted list of fiscal-year integers present in the database.
    """
    return list_fiscal_years()


@_make_tool
def filter_years_in_range_tool(start_year: int, end_year: int) -> List[int]:
    """Filter the universe of fiscal years to the inclusive interval provided.

    Args:
        start_year: First fiscal year of the desired interval (e.g., ``2011``).
        end_year:   Last fiscal year of the desired interval (e.g., ``2013``).

    Returns:
        A list of fiscal years that both fall within ``[start_year, end_year]``
        *and* exist in the database.
    """
    return filter_years_in_range(start_year, end_year)


@_make_tool
def list_grant_types_tool() -> List[str]:
    """Return the textual names of every grant type stored in the database.

    Args:
        None

    Returns:
        A list of strings such as ``["restricted_stock", "stock_options"]``.
    """
    return list_grant_types()


@_make_tool
def get_batch_ids_tool(year: int, grant_type_name: str) -> List[int]:
    """Return the primary-key IDs for all batches of the specified grant type.

    Args:
        year: Fiscal year whose batches we are querying (e.g., ``2012``).
        grant_type_name: The grant-type label (e.g., ``"restricted_stock"``).

    Returns:
        A list of integer batch IDs matching the criteria.
    """
    return get_batch_ids(year, grant_type_name)


@_make_tool
def get_batch_shares_tool(batch_id: int) -> int:
    """Return the ``shares_granted`` value for a single grant batch.

    Args:
        batch_id: Primary-key identifier of the grant batch.

    Returns:
        The number of shares granted in that batch as an integer.
    """
    return get_batch_shares(batch_id)


@_make_tool
def add_integers_tool(values: List[int]) -> int:
    """Return the arithmetic sum of the provided integers.

    Args:
        values: A list of integers to be added together.

    Returns:
        The integer sum of ``values``.
    """
    return add_integers(values)

###############################################################################
# Decoy / distraction tools – exposed for completeness                       #
###############################################################################

@_make_tool
def get_total_shares_any_type_tool(year: int) -> int:
    """(Decoy) Return total shares granted **across all grant types** in a year.

    Args:
        year: Fiscal year to aggregate (e.g., ``2014``).

    Returns:
        The sum of ``shares_granted`` for *all* grant types in ``year``.
    """
    return get_total_shares_any_type(year)


@_make_tool
def get_average_shares_for_year_tool(year: int) -> float:
    """(Decoy) Return the average shares per batch for the given year.

    Args:
        year: Fiscal year to analyse (e.g., ``2015``).

    Returns:
        The arithmetic mean of ``shares_granted`` across every batch in
        ``year``.
    """
    return get_average_shares_for_year(year)

###############################################################################
# Public export consumed by *agent_runner.py*                                 #
###############################################################################

TOOLS = [
    list_fiscal_years_tool,
    filter_years_in_range_tool,
    list_grant_types_tool,
    get_batch_ids_tool,
    get_batch_shares_tool,
    add_integers_tool,
    # decoys
    get_total_shares_any_type_tool,
    get_average_shares_for_year_tool,
]
