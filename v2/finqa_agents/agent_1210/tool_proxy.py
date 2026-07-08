from __future__ import annotations

"""Tool proxy that exposes every domain-specific helper from `tools_augmented.py`
through the `@tool` decorator expected by the *smolagents* library.  The
wrapper functions add the minimal docstrings required by *smolagents* so that
parameter schemas can be inferred automatically.  `agent_runner.py` simply
imports the `TOOLS` list defined below.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_period_names,
    list_obligation_types,
    get_obligation_amount,
    get_sublease_income,
    # distractors
    list_misc_income_categories,
    get_misc_income,
)

# ---------------------------------------------------------------------------
#  Primary tools – actually needed to solve the evaluation task
# ---------------------------------------------------------------------------

@_make_tool
def list_all_period_names_tool() -> List[str]:
    """Return an ordered list with the names of every reporting period."""
    return list_all_period_names()


@_make_tool
def list_obligation_types_tool(period_name: str) -> List[str]:
    """List every obligation type stored for the chosen period.

    Args:
        period_name: The textual name of the reporting period (e.g., "2009").
    """
    return list_obligation_types(period_name)


@_make_tool
def get_obligation_amount_tool(period_name: str, obligation_type: str) -> float:
    """Return the monetary amount (in millions) of the specified obligation.

    Args:
        period_name: The period whose obligation you want to inspect.
        obligation_type: The obligation type of interest (e.g., "rent").
    """
    return get_obligation_amount(period_name, obligation_type)


@_make_tool
def get_sublease_income_tool(period_name: str) -> float:
    """Return the sub-lease rental income for the given period.

    Args:
        period_name: The textual name of the reporting period.
    """
    return get_sublease_income(period_name)

# ---------------------------------------------------------------------------
#  Distractor / supplementary tools (not required for the optimal solution)
# ---------------------------------------------------------------------------

@_make_tool
def list_misc_income_categories_tool(period_name: str) -> List[str]:
    """Return the miscellaneous income categories recorded for a period.

    Args:
        period_name: The textual name of the reporting period.
    """
    return list_misc_income_categories(period_name)


@_make_tool
def get_misc_income_tool(period_name: str, category: str) -> float:
    """Return the miscellaneous income amount for a category in the period.

    Args:
        period_name: The textual name of the reporting period.
        category: The miscellaneous income category (e.g., "parking").
    """
    return get_misc_income(period_name, category)

# ---------------------------------------------------------------------------
#  List of tool callables to be imported by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_period_names_tool,
    list_obligation_types_tool,
    get_obligation_amount_tool,
    get_sublease_income_tool,
    # distractors
    list_misc_income_categories_tool,
    get_misc_income_tool,
]
