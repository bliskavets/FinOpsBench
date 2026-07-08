from __future__ import annotations

"""Proxy module that exposes the helpers in *tools_augmented.py* as
smol-agents compatible tools.

Each wrapper function is decorated with ``@_make_tool`` **and** provides a
Google-style docstring that lists every argument and the return value.  This
level of detail is required because *smolagents* automatically turns the
docstring + type hints into an OpenAI function-calling JSON schema.  If a
parameter is undocumented the library raises a ``DocstringParsingException``
(as seen in the traceback).

Only a thin wrapper layer is implemented here – all real logic lives in
*tools_augmented.py*.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    compare_numbers,
    filter_by_year_and_class,
    get_inflow_amount_for_acquisition,
    get_outflow_total_for_year,
    list_asset_classes,
    search_acquisitions,
    sum_values,
)

###############################################################################
# Core tools – needed for the optimal reasoning path
###############################################################################


@_make_tool
def search_acquisitions_tool(keyword: str) -> List[int]:
    """Return IDs of acquisitions whose text fields contain *keyword*.

    Args:
        keyword (str): Case-insensitive keyword to look for in the acquisition
            *description*, *counter-party* or *label* columns.

    Returns:
        List[int]: Primary-key IDs of matching acquisitions (may be empty).
    """

    return search_acquisitions(keyword)


@_make_tool
def filter_by_year_and_class_tool(
    acquisition_ids: List[int],
    year: int,
    asset_class: str,
) -> List[int]:
    """Filter a list of acquisitions by fiscal year **and** asset-class.

    Args:
        acquisition_ids (List[int]): Candidate acquisition IDs to evaluate.
        year (int): Fiscal year the acquisition must match (e.g. ``2014``).
        asset_class (str): Asset-class name that the acquisition must belong
            to (case-insensitive, e.g. ``"Fixed Income"``).

    Returns:
        List[int]: IDs from *acquisition_ids* that satisfy both criteria.  The
        original ordering is preserved.
    """

    return filter_by_year_and_class(acquisition_ids, year, asset_class)


@_make_tool
def get_inflow_amount_for_acquisition_tool(acquisition_id: int) -> float:
    """Return the **total inflow** amount linked to an acquisition.

    Args:
        acquisition_id (int): Primary-key ID of the acquisition.

    Returns:
        float: Sum of *inflow* entries (USD **billions**).  Raises
        ``ValueError`` if no inflow data exist.
    """

    return get_inflow_amount_for_acquisition(acquisition_id)


@_make_tool
def compare_numbers_tool(a: float, b: float, operator: str = ">") -> bool:
    """Compare two numbers using a relational operator.

    Args:
        a (float): First numeric operand.
        b (float): Second numeric operand.
        operator (str, optional): Comparison operator – one of
            ``">"``, ``"<"``, ``">="``, ``"<="``, ``"=="`` or ``"!="``.
            Defaults to ``">"``.

    Returns:
        bool: ``True`` if the expression ``a <operator> b`` is satisfied,
        otherwise ``False``.
    """

    return compare_numbers(a, b, operator)

###############################################################################
# Supplementary / distraction tools – not required but exposed for completeness
###############################################################################


@_make_tool
def sum_values_tool(values: List[float]) -> float:
    """Return the arithmetic sum of a sequence of numbers.

    Args:
        values (List[float]): Iterable of numeric values to add.

    Returns:
        float: Sum of *values*.
    """

    return sum_values(values)


@_make_tool
def list_asset_classes_tool() -> List[str]:
    """List all asset-class names present in the synthetic database.

    Args:
        None

    Returns:
        List[str]: Asset-class names sorted alphabetically.
    """

    return list_asset_classes()


@_make_tool
def get_outflow_total_for_year_tool(asset_class: str, year: int) -> float:
    """Return total *outflows* for an asset-class in a given year.

    Args:
        asset_class (str): Asset-class name (case-insensitive).
        year (int): Fiscal year to aggregate (e.g. ``2014``).

    Returns:
        float: Cumulative outflow magnitude expressed as a positive number
        (USD billions).  ``0.0`` if no matching rows exist.
    """

    return get_outflow_total_for_year(asset_class, year)

###############################################################################
# Export list consumed by agent_runner.py
###############################################################################

TOOLS = [
    search_acquisitions_tool,
    filter_by_year_and_class_tool,
    get_inflow_amount_for_acquisition_tool,
    compare_numbers_tool,
    sum_values_tool,
    list_asset_classes_tool,
    get_outflow_total_for_year_tool,
]
