from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions implemented in *tools_augmented.py* as fully
featured *smolagents* tools.  The wrappers add **no extra logic** – they just
meet the doc-string / signature requirements of the `@tool` decorator so that
`smolagents` can automatically build the JSON schemas that are used for
function-calling.

Every public tool must:
1. Carry a complete doc-string that lists *all* arguments in an ``Args:``
   section and the result in a ``Returns:`` section.
2. Be decorated with ``@_make_tool``.
3. Be collected inside the public ``TOOLS`` list so `agent_runner.py` can pass
   them to the agent.
"""

from typing import List

from tools_augmented import (
    list_all_products,
    get_product_sector,
    get_product_id,
    get_metric_id,
    get_yearly_metric_value,
    calculate_percent_decrease,
    get_random_financial_quote,
)

# ---------------------------------------------------------------------------
# Import the smolagents decorator.  We raise an informative error if the
# library is missing so that static analysis still works.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
except ModuleNotFoundError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for tool execution. Install it via\n"
        "    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Tool wrappers – ultra-thin veneers around the primitives from
# *tools_augmented.py*.  The only purpose of these wrappers is to provide
# doc-strings that satisfy the schema generator of *smolagents*.
# ---------------------------------------------------------------------------


@_make_tool
def list_all_products_tool() -> List[str]:
    """Return the names of every product stored in the synthetic database.

    Args:
    Returns:
        A list with the *exact* product names present in the DB, sorted
        alphabetically.
    """

    return list_all_products()


@_make_tool
def get_product_sector_tool(product_name: str) -> str:
    """Return the business sector for a given product.

    Args:
        product_name: The full, case-sensitive product name as stored in the
            database.
    Returns:
        The sector (e.g. "Printing & Graphics") that the product belongs to.
    """

    return get_product_sector(product_name)


@_make_tool
def get_product_id_tool(product_name: str) -> int:
    """Translate a product name into its internal numeric identifier.

    Args:
        product_name: The exact product name found in the database.
    Returns:
        The unique integer id that represents the product in the schema.
    """

    return get_product_id(product_name)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a metric name (e.g. ``"sales"``) into its numeric id.

    Args:
        metric_name: The metric label – for example ``"sales"`` or
            ``"operating_profit"`` – exactly as stored in the DB.
    Returns:
        The integer id that uniquely identifies the metric.
    """

    return get_metric_id(metric_name)


@_make_tool
def get_yearly_metric_value_tool(product_id: int, metric_id: int, year: int) -> float:  # noqa: E501
    """Fetch the numeric value of a metric for a product in a specific year.

    Args:
        product_id: Integer id of the product (see ``get_product_id_tool``).
        metric_id:  Integer id of the metric  (see ``get_metric_id_tool``).
        year:       Four-digit calendar year (e.g. 2009).
    Returns:
        The stored numeric value – typically a *float*.
    """

    return get_yearly_metric_value(product_id, metric_id, year)


@_make_tool
def calculate_percent_decrease_tool(previous_value: float, current_value: float) -> str:  # noqa: E501
    """Calculate the percentage decrease from one value to another.

    Args:
        previous_value: The baseline (earlier) numeric amount.
        current_value:  The later numeric amount being compared.
    Returns:
        The percentage decrease, rounded to the nearest whole number and
        formatted as a string such as ``"21%"``.
    """

    return calculate_percent_decrease(previous_value, current_value)


@_make_tool
def get_random_financial_quote_tool() -> str:
    """Return a random inspirational quote about markets and finance.

    Args:
    Returns:
        A single-sentence quote – purely decorative and not used in analysis.
    """

    return get_random_financial_quote()


# ---------------------------------------------------------------------------
# Public list imported by `agent_runner.py`.
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_products_tool,
    get_product_sector_tool,
    get_product_id_tool,
    get_metric_id_tool,
    get_yearly_metric_value_tool,
    calculate_percent_decrease_tool,
    get_random_financial_quote_tool,
]
