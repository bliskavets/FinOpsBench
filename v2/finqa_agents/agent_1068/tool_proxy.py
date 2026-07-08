from __future__ import annotations

"""tool_proxy.py
---------------------------------------------------------------------
This module exposes *callable tools* for the synthetic finance environment so
that they can be consumed by **smolagents**.  Each public function is a thin
wrapper around the helper functions defined in ``tools_augmented.py`` but is
additionally decorated with ``@_make_tool`` which lets smolagents auto-derive
JSON schemas for the function signatures.

The list named ``TOOLS`` is what ``agent_runner.py`` imports and passes to the
``ToolCallingAgent``.
---------------------------------------------------------------------"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_entities,
    list_metric_types,
    find_metric_codes_by_keyword,
    get_years_with_metric,
    latest_common_year,
    get_metric_value,
    get_cumulative_total_return,
    get_dividend_yield,
    get_pe_ratio,
)

###############################################################################
#                            Tool definitions                                 #
###############################################################################


@_make_tool
def list_entities_tool() -> List[str]:
    """Return an alphabetically-sorted list of every entity in the database.

    Returns:
        List[str]: Company / index names sorted A→Z.
    """
    return list_entities()


@_make_tool
def list_metric_types_tool() -> Dict[str, str]:
    """Return a mapping *metric_code → human-readable description*.

    Returns:
        Dict[str, str]: Keys are metric codes (e.g. ``cumulative_total_return``)
        and values are textual descriptions.
    """
    return list_metric_types()


@_make_tool
def find_metric_codes_by_keyword_tool(keyword: str, case_sensitive: bool = False) -> List[str]:
    """Search metric descriptions for *keyword* and return matching codes.

    Args:
        keyword: Term to look for inside each metric description.
        case_sensitive: If ``True`` the search honours case; otherwise it is
            case-insensitive.

    Returns:
        List[str]: Metric codes whose description contains *keyword*.
    """
    return find_metric_codes_by_keyword(keyword, case_sensitive=case_sensitive)


@_make_tool
def get_years_with_metric_tool(entity: str, metric_code: str) -> List[int]:
    """List calendar years for which *entity* has data for *metric_code*.

    Args:
        entity: Company or index name.
        metric_code: Metric-type code of interest.

    Returns:
        List[int]: Sorted list of years.
    """
    return get_years_with_metric(entity, metric_code)


@_make_tool
def latest_common_year_tool(entity_a: str, entity_b: str, metric_code: str) -> int:
    """Return the latest year where **both** entities have *metric_code* data.

    Args:
        entity_a: First entity name.
        entity_b: Second entity name.
        metric_code: Metric-type code.

    Returns:
        int: Most recent common calendar year.
    """
    return latest_common_year(entity_a, entity_b, metric_code)


@_make_tool
def get_metric_value_tool(entity: str, metric_code: str, year: int) -> float:
    """Fetch the numeric value for an *(entity, metric_code, year)* triple.

    Args:
        entity: Company or index name.
        metric_code: Metric-type code.
        year: Calendar year.

    Returns:
        float: Metric value.
    """
    return get_metric_value(entity, metric_code, year)


@_make_tool
def get_cumulative_total_return_tool(entity: str, year: int) -> float:
    """Return *cumulative total return* for the specified entity & year.

    Args:
        entity: Company or index name.
        year: Calendar year.

    Returns:
        float: Cumulative total return value (USD).
    """
    return get_cumulative_total_return(entity, year)


# --------------------------- distraction tools ------------------------------

@_make_tool
def get_dividend_yield_tool(entity: str, year: int) -> float:
    """Return the annual dividend yield (%) – likely irrelevant to the task.

    Args:
        entity: Company or index name.
        year: Calendar year.

    Returns:
        float: Dividend yield percentage.
    """
    return get_dividend_yield(entity, year)


@_make_tool
def get_pe_ratio_tool(entity: str, year: int) -> float:
    """Return the price-to-earnings ratio – another distractor metric.

    Args:
        entity: Company or index name.
        year: Calendar year.

    Returns:
        float: P/E ratio.
    """
    return get_pe_ratio(entity, year)


###############################################################################
# Public list consumed by agent_runner.py                                     #
###############################################################################

TOOLS = [
    list_entities_tool,
    list_metric_types_tool,
    find_metric_codes_by_keyword_tool,
    get_years_with_metric_tool,
    latest_common_year_tool,
    get_metric_value_tool,
    get_cumulative_total_return_tool,
    get_dividend_yield_tool,
    get_pe_ratio_tool,
]
