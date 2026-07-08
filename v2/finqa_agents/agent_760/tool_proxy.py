from __future__ import annotations

"""tool_proxy.py

A light-weight bridge that exposes the low-level helper functions living in
*tools_augmented.py* as smolagents-compatible tools so that *agent_runner.py*
can import and use them.

Only three tools are actually necessary for the scenario:
    1. list_award_categories
    2. get_vested_fair_value
    3. add_numbers

Each wrapper keeps the original function signature intact and is decorated with
``@_make_tool`` so that *smolagents* recognises it.
"""

from typing import List, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_award_categories as _list_award_categories,
    get_vested_fair_value as _get_vested_fair_value,
    add_numbers as _add_numbers,
)

###############################################################################
#                               TOOL WRAPPERS                                #
###############################################################################


@_make_tool
def list_award_categories_tool(with_description: bool = False) -> List[Union[str, dict]]:  # noqa: D401, E501
    """Return the award-category identifiers stored in the synthetic DB.

    Args:
        with_description (bool, optional): If ``True`` each element of the
            returned list is a *dict* with keys ``name`` and ``description``.
            If ``False`` (default) a simple list of strings is returned.

    Returns
    -------
    list
        Either a list of strings or a list of dictionaries, depending on the
        *with_description* flag.
    """

    return _list_award_categories(with_description)


@_make_tool
def get_vested_fair_value_tool(category_name: str, year: int) -> float:  # noqa: D401
    """Return the total fair value (USD millions) that **vested** in *year*.

    Args:
        category_name: One of the identifiers obtained from
            ``list_award_categories_tool`` (e.g. ``"restricted_stock"``).
        year: Calendar year of interest (e.g. ``2013``).

    Returns
    -------
    float
        Total fair value (in millions of USD) vested for ``category_name``
        during ``year``.
    """

    return _get_vested_fair_value(category_name, year)


@_make_tool
def add_numbers_tool(a: Union[int, float, str], b: Union[int, float, str]) -> float:  # noqa: D401, E501
    """Simple arithmetic helper that returns *a + b* as ``float``.

    Args:
        a: First addend.
        b: Second addend.

    Returns
    -------
    float
        The sum ``a + b``.
    """

    return _add_numbers(a, b)


###############################################################################
#                      List of tools consumed by the agent                    #
###############################################################################

TOOLS = [
    list_award_categories_tool,
    get_vested_fair_value_tool,
    add_numbers_tool,
]
