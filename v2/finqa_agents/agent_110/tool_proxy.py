from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the helper functions in *tools_augmented.py* as **smolagents** tools so
that `agent_runner.py` can import and use them.

Each public function is wrapped with the `@_make_tool` decorator, which turns
it into a *Tool* object understood by the `smolagents` runtime.  The docstrings
strictly follow the Google/Numpy-style section headers ("Args:", "Returns:") so
that *smolagents* can parse them into JSON schemas without errors.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_entities,
    get_consolidated_entity_ids,
    get_entity_id_by_name,
    get_year_end_unrecognized_tax_balance,
    calculate_difference,
    get_segment_financials,
    get_fx_rate,
)

###############################################################################
# Core tools – required for the correct reasoning chain
###############################################################################


@_make_tool
def list_all_entities_tool() -> List[str]:
    """Return an alphabetically-sorted list with the names of *all* legal
    entities stored in the synthetic finance database.

    Args:
    Returns:
        List[str]: Entity names.
    """

    return list_all_entities()


@_make_tool
def get_consolidated_entity_ids_tool() -> List[int]:
    """Return the internal ``entity_id`` values whose results are consolidated.

    Args:
    Returns:
        List[int]: ID(s) representing consolidated entities.
    """

    return get_consolidated_entity_ids()


@_make_tool
def get_entity_id_by_name_tool(name: str) -> int:  # noqa: D401
    """Translate a human-readable entity *name* into its numeric ``entity_id``.

    Args:
        name (str): Exact entity name, e.g. ``"AES Consolidated"``.
    Returns:
        int: Corresponding internal identifier.
    """

    return get_entity_id_by_name(name)


@_make_tool
def get_year_end_unrecognized_tax_balance_tool(entity_id: int, year: int) -> int:
    """Fetch the balance (in millions USD) of unrecognized tax benefits as of
    31-Dec of *year* for the given *entity_id*.

    Args:
        entity_id (int): Internal identifier of the entity.
        year (int): Fiscal year (e.g. ``2016``).
    Returns:
        int: Balance in millions.
    """

    return get_year_end_unrecognized_tax_balance(entity_id, year)


@_make_tool
def calculate_difference_tool(later_balance: int, earlier_balance: int) -> int:
    """Compute ``later_balance − earlier_balance``.

    Args:
        later_balance (int): Balance for the more recent year.
        earlier_balance (int): Balance for the prior year.
    Returns:
        int: Net change (millions).
    """

    return calculate_difference(later_balance, earlier_balance)

###############################################################################
# Distractor / supplementary tools (not needed for the optimal answer)
###############################################################################


@_make_tool
def get_segment_financials_tool(segment_name: str) -> Tuple[int, int]:
    """Return the (revenue_million, operating_income_million) for a business
    *segment_name*.

    Although irrelevant to the target question, this tool is exposed to add
    noise to the tool space.

    Args:
        segment_name (str): Segment label, e.g. ``"Utilities"``.
    Returns:
        Tuple[int, int]: ``(revenue_million, operating_income_million)``.
    """

    return get_segment_financials(segment_name)


@_make_tool
def get_fx_rate_tool(currency: str, year: int = 2016) -> float:
    """Return the FX rate (currency → USD) for the specified *year*.

    This helper is likewise a distractor.

    Args:
        currency (str): ISO currency code, e.g. ``"EUR"``.
        year (int, optional): Year for which the rate is requested. Defaults to
            ``2016``.
    Returns:
        float: FX rate.
    """

    return get_fx_rate(currency, year)

###############################################################################
# The list that agent_runner.py expects
###############################################################################

TOOLS = [
    # Core tools -----------------------------------------------------------
    list_all_entities_tool,
    get_consolidated_entity_ids_tool,
    get_entity_id_by_name_tool,
    get_year_end_unrecognized_tax_balance_tool,
    calculate_difference_tool,
    # Distractors -----------------------------------------------------------
    get_segment_financials_tool,
    get_fx_rate_tool,
]