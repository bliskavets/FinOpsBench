from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A very thin *adapter* that exposes the helper functions defined in
``tools_augmented.py`` to HuggingFace’s *smolagents* framework.  Every helper
is wrapped with the ``@_make_tool`` decorator so the agent can invoke it via
function-calling messages.  All docstrings follow the Google/NumPy style that
*smolagents* expects, i.e. they contain an ``Args`` (or ``Returns``) section
with every parameter documented – otherwise JSON-schema generation will fail.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level domain helpers – *not* directly visible to the LLM
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_metric_id_by_alias,
    get_metric_value,
    list_metrics_in_category,
    search_metrics_by_keyword,
    compare_metric_values,
    get_random_metric_value,
)

# ---------------------------------------------------------------------------
# Tool wrappers – each decorated function becomes an invokable tool
# ---------------------------------------------------------------------------


@_make_tool
def find_metric_id_by_alias_tool(alias: str) -> Optional[int]:
    """Return the internal ``metric_id`` that corresponds to *alias*.

    Args:
        alias: Any human-readable shorthand for a metric – the match is
            case-insensitive and ignores punctuation (e.g. "basel i tier1 common capital").

    Returns:
        The unique ``metric_id`` if the alias can be resolved, otherwise ``None``.
    """

    return find_metric_id_by_alias(alias)


@_make_tool
def get_metric_value_tool(metric_id: int, year: int) -> Optional[int]:
    """Retrieve the numeric value (in *millions* of USD) for a metric and year.

    Args:
        metric_id: The identifier obtained via :func:`find_metric_id_by_alias_tool`.
        year: Fiscal / reporting year (for example, ``2013``).

    Returns:
        The metric value (millions USD) or ``None`` if no value exists.
    """

    return get_metric_value(metric_id, year)


@_make_tool
def list_metrics_in_category_tool(category_name: str) -> List[str]:
    """List all canonical metric names that belong to *category_name*.

    Args:
        category_name: Category label such as ``"capital"`` or ``"risk"``.

    Returns:
        A list of canonical metric names contained in the category (can be empty).
    """

    return list_metrics_in_category(category_name)


@_make_tool
def search_metrics_by_keyword_tool(keyword: str) -> List[str]:
    """Fuzzy-search metric names containing *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to look for inside metric names, e.g. ``"Tier 1"``.

    Returns:
        A list of canonical metric names whose *lower-cased* form contains the keyword.
    """

    return search_metrics_by_keyword(keyword)


@_make_tool
def compare_metric_values_tool(alias_a: str, alias_b: str, year: int) -> str:
    """Compare two metrics for the same *year* and indicate which is larger.

    Args:
        alias_a: Alias of the **first** metric (left-hand side).
        alias_b: Alias of the **second** metric (right-hand side).
        year: Fiscal / reporting year to compare (e.g. ``2013``).

    Returns:
        "yes" if the value associated with *alias_a* is greater than that of
        *alias_b*; "no" otherwise.  If either value is unavailable, returns "n/a".
    """

    return compare_metric_values(alias_a, alias_b, year)


@_make_tool
def get_random_metric_value_tool(year: int) -> int:
    """Return a **random** metric value for the specified *year* (distractor).

    Args:
        year: Fiscal year from which to sample a random metric value.

    Returns:
        An integer representing a randomly selected metric value (millions USD).
    """

    return get_random_metric_value(year)


# ---------------------------------------------------------------------------
# Public export – *agent_runner.py* expects a list named ``TOOLS``
# ---------------------------------------------------------------------------

TOOLS = [
    find_metric_id_by_alias_tool,
    get_metric_value_tool,
    list_metrics_in_category_tool,
    search_metrics_by_keyword_tool,
    compare_metric_values_tool,
    get_random_metric_value_tool,
]
