from __future__ import annotations
"""tool_proxy.py – exposes the helper functions present in
`tools_augmented.py` as *smolagents* `Tool` objects.  Each wrapper contains
fully-fledged Google-style docstrings so that `smolagents` can generate a JSON
schema for arguments and return-types.  The wrappers are grouped in two
categories:  
1. Core tools – strictly necessary to solve the accounting question.  
2. Supplementary tools – additional but ultimately irrelevant helpers that are
   still made available to the agent to increase the search space.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain-specific helper functions (pure business logic – *no* LLM)
# ---------------------------------------------------------------------------
from tools_augmented import (
    # Core helpers
    list_all_metric_ids,
    get_metric_name,
    get_years_available,
    get_metric_value,
    compute_ratio,
    search_metric_ids_by_keywords,
    # Extras / distracting helpers
    get_metric_description,
    list_all_divisions,
    get_division_metric_value,
    list_glossary_terms,
    get_currency_rate,
)

###############################################################################
# 1️⃣  Core wrappers – essential to obtain the final numerical answer         #
###############################################################################

@_make_tool
def list_all_metric_ids_tool() -> List[int]:
    """Return the *numeric* identifiers of **all** accounting metrics stored.

    Args:
        None
    Returns:
        List[int]: Every metric id present in the database (ordered by id).
    """

    return list_all_metric_ids()


@_make_tool
def get_metric_name_tool(metric_id: int) -> str:
    """Translate a metric identifier into its canonical *name*.

    Args:
        metric_id (int): Primary-key id of the metric in table ``metrics``.

    Returns:
        str: The metric name, e.g. "changes_in_assets_liabilities_net".
    """

    return get_metric_name(metric_id)


@_make_tool
def get_years_available_tool(metric_id: int) -> List[int]:
    """List the fiscal years for which a metric value is stored.

    Args:
        metric_id (int): Identifier of the accounting metric of interest.

    Returns:
        List[int]: Sorted list of fiscal years (e.g. ``[2016, 2015, 2014]``).
    """

    return get_years_available(metric_id)


@_make_tool
def get_metric_value_tool(metric_id: int, year: int) -> float:
    """Fetch the amount (in millions USD) for a metric/year pair.

    Args:
        metric_id (int): Identifier of the accounting metric.
        year (int): Fiscal year for which the amount is requested.

    Returns:
        float: Value expressed in *millions* of USD.
    """

    return get_metric_value(metric_id, year)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, decimals: int = 2) -> float:
    """Compute and round a ratio according to financial conventions.

    Args:
        numerator (float): Numerator of the ratio.
        denominator (float): Denominator of the ratio (must be non-zero).
        decimals (int, optional): Number of decimal places to round to. Defaults to ``2``.

    Returns:
        float: The rounded ratio ``numerator / denominator``.
    """

    return compute_ratio(numerator, denominator, decimals)


@_make_tool
def search_metric_ids_by_keywords_tool(keywords: List[str]) -> List[int]:
    """Find metric ids whose *names* contain **all** provided keywords.

    Args:
        keywords (List[str]): Case-insensitive substrings that must each be
            present in the metric name.

    Returns:
        List[int]: Metric ids matching the search criteria (possibly empty).
    """

    return search_metric_ids_by_keywords(keywords)

###############################################################################
# 2️⃣  Supplementary / distraction wrappers – not required for the solution  #
###############################################################################

@_make_tool
def get_metric_description_tool(metric_id: int) -> str:
    """Return the human-readable description of a metric.

    Args:
        metric_id (int): Identifier of the metric.

    Returns:
        str: Textual description stored in the database.
    """

    return get_metric_description(metric_id)


@_make_tool
def list_all_divisions_tool() -> List[str]:
    """List the business divisions defined in the database (noise).

    Args:
        None
    Returns:
        List[str]: Names of the divisions.
    """

    return list_all_divisions()


@_make_tool
def get_division_metric_value_tool(division_name: str, metric_name: str, year: int) -> float:
    """Retrieve a *division-level* metric value (mostly a decoy).

    Args:
        division_name (str): Exact name of the division (case-insensitive).
        metric_name (str): Canonical metric name (case-insensitive).
        year (int): Fiscal year.

    Returns:
        float: Amount expressed in millions of USD.
    """

    return get_division_metric_value(division_name, metric_name, year)


@_make_tool
def list_glossary_terms_tool() -> List[str]:
    """Return the glossary terms present in the database (irrelevant).

    Args:
        None
    Returns:
        List[str]: Glossary terms.
    """

    return list_glossary_terms()


@_make_tool
def get_currency_rate_tool(year: int, currency_code: str) -> float:
    """Return the USD exchange rate for a given currency and year (decoy).

    Args:
        year (int): Fiscal year (e.g. ``2016``).
        currency_code (str): ISO currency code (e.g. ``"EUR"``).

    Returns:
        float: USD per unit of the selected currency.
    """

    return get_currency_rate(year, currency_code)

###############################################################################
# 3️⃣  Public export – list of Tool objects consumed by `agent_runner.py`     #
###############################################################################

TOOLS = [
    # Core tools
    list_all_metric_ids_tool,
    get_metric_name_tool,
    get_years_available_tool,
    get_metric_value_tool,
    compute_ratio_tool,
    search_metric_ids_by_keywords_tool,
    # Extras (noise)
    get_metric_description_tool,
    list_all_divisions_tool,
    get_division_metric_value_tool,
    list_glossary_terms_tool,
    get_currency_rate_tool,
]
