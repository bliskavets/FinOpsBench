from __future__ import annotations

"""
tool_proxy.py
-------------
This module exposes *decorated* versions of the low-level helper functions
implemented in ``tools_augmented.py`` so that they can be consumed by the
smolagents `ToolCallingAgent` used in ``agent_runner.py``.

The pattern follows the positive example supplied in the instructions:
 • each function from ``tools_augmented`` that we want the LLM to be able to
   call is wrapped in a thin façade and decorated with
   ``@smolagents.tools.tool`` (aliased here as ``_make_tool``).
 • every docstring explicitly documents *all* parameters because smolagents
   auto-generates the JSON schema for function-calling from the docstring.

Finally, the list ``TOOLS`` aggregates the decorated callables and is what
``agent_runner.py`` imports.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_single_year_labels_between as _list_single_year_labels_between,
    map_year_label_to_id as _map_year_label_to_id,
    get_category_id as _get_category_id,
    get_lease_obligation_amount as _get_lease_obligation_amount,
    compute_range as _compute_range,
    # optional / decoy helpers
    list_all_categories as _list_all_categories,
    get_sublease_income_amount as _get_sublease_income_amount,
    random_guarantee_amount as _random_guarantee_amount,
)

###############################################################################
#                               TOOL WRAPPERS                                #
###############################################################################


@_make_tool
def list_single_year_labels_between(start_year: int, end_year: int) -> List[str]:
    """Return 4-digit fiscal-year *labels* within an inclusive range.

    Args:
        start_year: Earliest year (e.g. 2008).
        end_year:   Latest year (e.g. 2012).

    Returns:
        A list of year labels (strings) sorted in ascending order.  Labels that
        are not exactly four digits long are excluded (thus the umbrella label
        "2013 and thereafter" is filtered out).
    """

    return _list_single_year_labels_between(start_year, end_year)


@_make_tool
def map_year_label_to_id(label: str) -> int:
    """Translate a fiscal-year *label* to its internal database identifier.

    Args:
        label: Fiscal-year label such as "2010".

    Returns:
        Integer id of that fiscal year inside the SQLite database.
    """

    return _map_year_label_to_id(label)


@_make_tool
def get_category_id(category_name: str) -> int:
    """Return the internal id associated with a lease category.

    Args:
        category_name: Human-readable category name (e.g. "office").

    Returns:
        Integer id used in the DB schema.
    """

    return _get_category_id(category_name)


@_make_tool
def get_lease_obligation_amount(
    fiscal_year_id: int,
    category_id: int,
    obligation_type: str,
) -> float:
    """Fetch the numeric amount for a given lease obligation.

    Args:
        fiscal_year_id: Internal id of the fiscal year (see ``map_year_label_to_id``).
        category_id:    Internal id of the lease category (see ``get_category_id``).
        obligation_type: Obligation type string – e.g. "rent", "sublease_income".

    Returns:
        Amount stored in the database as a floating-point number.
    """

    return _get_lease_obligation_amount(fiscal_year_id, category_id, obligation_type)


@_make_tool
def compute_range(values: List[float]) -> float:
    """Compute *max(values) − min(values)*.

    Args:
        values: List of numeric values.

    Returns:
        Mathematical range of the supplied values.
    """

    return _compute_range(values)

###############################################################################
# Optional / distractor tools – exposed for completeness                      #
###############################################################################


@_make_tool
def list_all_categories() -> List[str]:
    """List every lease-category name available in the database.

    Returns:
        A list of category names (strings).
    """

    return _list_all_categories()


@_make_tool
def get_sublease_income_amount(fiscal_year_id: int, category_id: int) -> float:
    """Retrieve the *sub-lease income* amount (may be negative) for a combo.

    Args:
        fiscal_year_id: Internal id of the fiscal year.
        category_id:    Internal id of the lease category.

    Returns:
        Sub-lease income amount as a float.
    """

    return _get_sublease_income_amount(fiscal_year_id, category_id)


@_make_tool
def random_guarantee_amount(year_label: str, subsidiary: str) -> float:
    """Return a (decoy) guarantee amount for a subsidiary in a given year.

    Args:
        year_label: 4-digit fiscal-year label (e.g. "2009").
        subsidiary: Name of the subsidiary company.

    Returns:
        Floating-point guarantee amount.  Irrelevant to the core task – exists
        only to add noise for the agent.
    """

    return _random_guarantee_amount(year_label, subsidiary)

###############################################################################
# Public export consumed by ``agent_runner.py``                               #
###############################################################################

TOOLS = [
    list_single_year_labels_between,
    map_year_label_to_id,
    get_category_id,
    get_lease_obligation_amount,
    compute_range,
    # supplementary / distraction tools
    list_all_categories,
    get_sublease_income_amount,
    random_guarantee_amount,
]
