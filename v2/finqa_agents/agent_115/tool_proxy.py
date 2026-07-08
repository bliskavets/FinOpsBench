from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions defined in *tools_augmented.py* as *smolagents*
compatible tools so that they can be invoked by the agent created in
``agent_runner.py``.

The only purpose of this file is to wrap the raw Python callables with the
``@smolagents.tools.tool`` decorator **and** collect the resulting decorated
functions inside the ``TOOLS`` list that the runner expects.

A *very* small but important detail: the *smolagents* library parses each
function's docstring to build a JSON schema describing its interface.  For
that parsing step to succeed, every argument must be explicitly documented
using the *Google-style* ``Args:`` section.  The previous version of this
file used *NumPy-style* ``Parameters`` blocks which the parser did **not**
recognise, causing a ``DocstringParsingException``.  The docstrings have
therefore been rewritten accordingly.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool
from tools_augmented import (
    list_modification_categories,
    find_modification_ids_by_phrase,
    get_modification_charge,
    compute_ratio,
    get_misc_expense,  #  ← purely a distractor ‑ not required for the answer
)

###############################################################################
# Core tools                                                                  #
###############################################################################


@_make_tool
def list_modification_categories_tool() -> List[Tuple[int, str]]:
    """Return every modification category in the synthetic finance database.

    Returns:
        List[Tuple[int, str]]: Each tuple is ``(mod_id, description)``.
    """

    return list_modification_categories()


@_make_tool
def find_modification_ids_by_phrase_tool(phrase: str) -> List[int]:
    """Search modification categories whose description contains a phrase.

    Args:
        phrase (str): Case-insensitive substring to search for inside the
            modification *description* field.

    Returns:
        List[int]: All ``mod_id`` values whose description matches the phrase
            (empty list if no match is found).
    """

    return find_modification_ids_by_phrase(phrase)


@_make_tool
def get_modification_charge_tool(mod_id: int, fiscal_year: int) -> float:
    """Return the recognised charge (USD millions) for a modification & year.

    Args:
        mod_id (int): Identifier of the modification category.
        fiscal_year (int): Fiscal year of interest (e.g. ``2005``).

    Returns:
        float: Charge amount in **millions** of USD.
    """

    return get_modification_charge(mod_id, fiscal_year)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float) -> float:
    """Compute ``numerator / denominator`` rounded to two decimal places.

    Args:
        numerator (float): The dividend.
        denominator (float): The divisor (must be non-zero).

    Returns:
        float: Result rounded to two decimals.
    """

    return compute_ratio(numerator, denominator)

###############################################################################
# Distractor / noise tool                                                     #
###############################################################################


@_make_tool
def get_misc_expense_tool(department: str, year: int) -> float:
    """Return miscellaneous expense for a department and fiscal year.

    This tool is *not* necessary to solve the target question; it simply
    enlarges the agent's action space.

    Args:
        department (str): Department name (e.g. ``"IT"``).
        year (int): Fiscal year of interest.

    Returns:
        float: Expense amount in millions of USD.
    """

    return get_misc_expense(department, year)

###############################################################################
# List of tools that the agent runner will import                             #
###############################################################################

TOOLS = [
    list_modification_categories_tool,
    find_modification_ids_by_phrase_tool,
    get_modification_charge_tool,
    compute_ratio_tool,
    #  Distractor
    get_misc_expense_tool,
]
