from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-specific helpers contained in ``tools_augmented.py`` as
`smolagents` Tool objects.  Each wrapper function simply forwards the call to
its underlying helper but *must* present a fully-formed Google-style docstring
because `smolagents` parses the docstring to build an OpenAI function-calling
JSON schema.  The previous version omitted argument descriptions and therefore
raised a ``DocstringParsingException``.

Only the TOOLS list is imported by ``agent_runner.py`` – it must contain the
wrapped (decorated) callables, *not* the raw helper functions.
"""

from typing import List, Dict, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_category_id_from_alias,
    get_category_name,
    list_available_metrics,
    get_sales_metric,
    get_revenue_components,
    get_revenue_component,
    sum_values,
    calculate_percentage,
)

###############################################################################
# Tool wrappers – the only purpose is to add the @tool decorator and a proper
# docstring that the smolagents JSON-schema generator can parse.
###############################################################################


@_make_tool
def get_category_id_from_alias_tool(alias: str) -> int:
    """Return the *canonical* category id for an arbitrary alias.

    Args:
        alias: Any spelling / capitalisation of the category name, e.g.
            "men", "Men's", "MEN".

    Returns:
        The integer id that uniquely identifies the category inside the
        database (e.g. **1** for the Men category).
    """

    return get_category_id_from_alias(alias)


@_make_tool
def get_category_name_tool(category_id: int) -> str:
    """Return the canonical category *name* for a given internal id.

    Args:
        category_id: The integer identifier obtained from
            ``get_category_id_from_alias_tool``.

    Returns:
        The canonical product-category name, e.g. "Men".
    """

    return get_category_name(category_id)


@_make_tool
def list_available_metrics_tool(category_id: int, year: int) -> List[str]:
    """List the metric identifiers stored for (*category_id*, *year*).

    Args:
        category_id: Internal category id of interest.
        year: Fiscal year (e.g. **2006**).

    Returns:
        A list of metric names such as ``["net_sales_thousands", "returns_thousands"]``.
    """

    return list_available_metrics(category_id, year)


@_make_tool
def get_sales_metric_tool(category_id: int, year: int, metric: str) -> int:
    """Fetch a numeric sales *amount* for the supplied coordinates.

    Args:
        category_id: Internal category id.
        year: Fiscal year (e.g. **2006**).
        metric: Name of the metric to retrieve, for example
            ``"net_sales_thousands"``.

    Returns:
        The stored **amount** corresponding to the requested metric (integer,
        expressed in *thousands* of dollars for the sales metrics).
    """

    return get_sales_metric(category_id, year, metric)


@_make_tool
def get_revenue_components_tool(year: int) -> Dict[str, int]:
    """Retrieve *all* recorded revenue components for a given year.

    Args:
        year: Fiscal year for which the components should be fetched, e.g.
            **2006**.

    Returns:
        A mapping of component name → amount.  Example::

            {
                "net_sales_thousands": 414_992,
                "license_revenues_thousands": 15_697,
                "total_net_revenues_thousands": 430_689,
            }
    """

    return get_revenue_components(year)


@_make_tool
def get_revenue_component_tool(year: int, component: str) -> int:
    """Convenience wrapper to fetch a *single* revenue component.

    Args:
        year: Fiscal year of interest.
        component: Component identifier exactly as stored in the database,
            e.g. ``"total_net_revenues_thousands"``.

    Returns:
        The numeric amount for the requested component.
    """

    return get_revenue_component(year, component)


@_make_tool
def sum_values_tool(values: List[Union[int, float]]) -> Union[int, float]:
    """Return the arithmetic sum of a sequence of numeric values.

    Args:
        values: A list of numbers (``int`` or ``float``) that should be added
            together.

    Returns:
        The arithmetic sum.  The return type matches the numeric family of the
        inputs (``int`` when all inputs are ints, otherwise ``float``).
    """

    # Ensure all items are numeric and promote to float for safety when mixing
    numeric_values: List[float] = [float(v) for v in values]
    return sum_values(numeric_values)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Express *part* as a percentage of *whole*.

    Args:
        part: Numerator value.
        whole: Denominator value.  Must be non-zero.
        decimals: Number of digits to keep after the decimal point in the
            returned percentage string.  Defaults to **1**.

    Returns:
        A formatted percentage string such as ``"59.4%"``.
    """

    return calculate_percentage(part, whole, decimals)

###############################################################################
# Public export – the list of Tool objects consumed by agent_runner.py
###############################################################################

TOOLS = [
    get_category_id_from_alias_tool,
    get_category_name_tool,
    list_available_metrics_tool,
    get_sales_metric_tool,
    get_revenue_components_tool,
    get_revenue_component_tool,
    sum_values_tool,
    calculate_percentage_tool,
]
