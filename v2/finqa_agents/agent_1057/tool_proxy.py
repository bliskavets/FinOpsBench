from __future__ import annotations

"""tool_proxy.py – Exposes the *tools_augmented* helpers as SmolAGENTS-compatible
wrappers so that `agent_runner.py` can import a ready-to-use `TOOLS` list.

Each wrapper uses the `@tool` decorator furnished by *smolagents* which attaches
an OpenAI-function-calling JSON schema to the function signature.  We simply
proxy the call straight through to the underlying implementation in
*tools_augmented.py*.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Concrete business-logic helpers (actual data access lives here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_countries_by_continent,
    get_doors_for_country,
    get_total_worldwide_doors,
    list_distractor_countries,
    get_metric_for_country,
    list_available_metrics,
)

# ---------------------------------------------------------------------------
# LLM-exposed wrappers – KEEP docstrings explicit for schema generation
# ---------------------------------------------------------------------------

@_make_tool
def list_countries_by_continent_tool(continent_keyword: str, primary_only: bool = True) -> List[str]:
    """Return country names whose *continent* matches *continent_keyword*.

    Args:
        continent_keyword: Name or substring of the continent (e.g. "Europe").
        primary_only: When True (default) countries outside the company’s
            primary disclosure are excluded.

    Returns:
        A **sorted** list of matching country names.
    """
    return list_countries_by_continent(continent_keyword, primary_only=primary_only)


@_make_tool
def get_doors_for_country_tool(as_of_date: str, country_name: str) -> int:
    """Return the *doors* metric for a single country on a given date.

    Args:
        as_of_date: Date string in the format ``YYYY-MM-DD`` (e.g. "2016-04-02").
        country_name: Full country name (case-insensitive).

    Returns:
        Integer door count for *country_name* on *as_of_date*.
    """
    return get_doors_for_country(as_of_date, country_name)


@_make_tool
def get_total_worldwide_doors_tool(as_of_date: str, primary_only: bool = True) -> int:
    """Return the worldwide door count for the specified date.

    Args:
        as_of_date: Date string ``YYYY-MM-DD``.
        primary_only: If True (default) excludes countries outside the primary
            disclosure from the total.

    Returns:
        Worldwide door total as an integer.
    """
    return get_total_worldwide_doors(as_of_date, primary_only=primary_only)


@_make_tool
def list_distractor_countries_tool() -> List[str]:
    """List country names that are considered *distractors* in the dataset.

    Returns:
        A **sorted** list of country names that should normally be excluded
        from official computations.
    """
    return list_distractor_countries()


@_make_tool
def get_metric_for_country_tool(as_of_date: str, country_name: str, metric: str) -> int:
    """General-purpose accessor for any metric in the wholesale_metrics table.

    Args:
        as_of_date: Date string ``YYYY-MM-DD``.
        country_name: Full country name.
        metric: Metric name (e.g. "doors", "sales_usd_millions").

    Returns:
        Integer value of *metric* for the specified country/date.
    """
    return get_metric_for_country(as_of_date, country_name, metric)


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return the distinct set of metric names stored in the database.

    Returns:
        A sorted list of metric name strings.
    """
    return list_available_metrics()


# ---------------------------------------------------------------------------
# The list consumed by `agent_runner.py`
# ---------------------------------------------------------------------------
TOOLS = [
    list_countries_by_continent_tool,
    get_doors_for_country_tool,
    get_total_worldwide_doors_tool,
    list_distractor_countries_tool,
    get_metric_for_country_tool,
    list_available_metrics_tool,
]
