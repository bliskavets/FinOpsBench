from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin *adapter layer* that exposes the raw helper functions in
``tools_augmented.py`` to HuggingFace’s *smolagents* runtime.  Each helper is
wrapped with ``@smolagents.tools.tool`` so that the agent can discover it and
issue JSON-style tool calls at inference time.

Only the wrappers (and the TOOLS list) are exported; no business logic lives
here.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_entities,
    get_entity_category,
    list_available_dates,
    fetch_cumulative_value,
    calculate_percentage_return,
    difference_between_two_returns,
)

###############################################################################
# Wrapped helpers – presented to the LLM as callable tools
###############################################################################


@_make_tool
def list_all_entities_tool() -> List[str]:
    """Return every entity present in the database (alphabetical).

    Returns:
        List[str]: A list of entity names sorted alphabetically.
    """

    return list_all_entities()


@_make_tool
def get_entity_category_tool(entity_name: str) -> str:
    """Return the *category* string associated with an entity.

    Args:
        entity_name: The exact name of the entity, e.g. "PMI" or "S&P 500".

    Returns:
        str: The category assigned to the entity (for example, "equity").
    """

    return get_entity_category(entity_name)


@_make_tool
def list_available_dates_tool() -> List[str]:
    """List every date string available in the database (ascending).

    Returns:
        List[str]: Dates such as "december 31 2015" ordered chronologically.
    """

    return list_available_dates()


@_make_tool
def fetch_cumulative_value_tool(entity_name: str, date_text: str) -> float:
    """Fetch the cumulative dollar value for an entity on a given date.

    Args:
        entity_name: Name of the entity (e.g. "PMI").
        date_text: Date string in the same format as stored in the DB
            (e.g. "december 31 2015").

    Returns:
        float: Cumulative dollar value assuming a $100 initial investment.
    """

    return fetch_cumulative_value(entity_name, date_text)


@_make_tool
def calculate_percentage_return_tool(
    entity_name: str, start_date: str, end_date: str
) -> float:
    """Calculate the cumulative percentage return between two dates.

    Args:
        entity_name: Entity to analyse, such as "PMI".
        start_date: Starting date (inclusive) in textual form.
        end_date: Ending date (inclusive) in textual form.

    Returns:
        float: Percentage return rounded to two decimal places.
    """

    return calculate_percentage_return(entity_name, start_date, end_date)


@_make_tool
def difference_between_two_returns_tool(
    entity_a: str, entity_b: str, start_date: str, end_date: str
) -> float:
    """Return the difference – *A minus B* – in cumulative percentage returns.

    Args:
        entity_a: The first entity in the comparison (numerator).
        entity_b: The second entity whose return will be subtracted.
        start_date: Start of the evaluation window (inclusive).
        end_date: End of the evaluation window (inclusive).

    Returns:
        float: Difference in returns, rounded to two decimals.
    """

    return difference_between_two_returns(entity_a, entity_b, start_date, end_date)


###############################################################################
# Public export: list of tools consumed by `agent_runner.py`
###############################################################################

TOOLS = [
    list_all_entities_tool,
    get_entity_category_tool,
    list_available_dates_tool,
    fetch_cumulative_value_tool,
    calculate_percentage_return_tool,
    difference_between_two_returns_tool,
]
