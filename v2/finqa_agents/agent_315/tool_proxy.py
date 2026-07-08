from __future__ import annotations

"""tool_proxy.py
This module re-exports all public helpers from *tools_augmented.py* as
SmolAgents-compatible tools.  Each wrapper is decorated with
``@smolagents.tools.tool`` so that the LLM can discover the function
signature and call the tool via JSON.

The important contract for **agent_runner.py** is that we expose **TOOLS** –
a list containing every wrapped tool object.
"""

from typing import List, Dict, Any

# ---------------------------------------------------------------------------
# Business-logic functions implemented in *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_clauses,
    summarise_clause_description,
    get_clause_metrics,
    get_metric_amount,
    calculate_effective_tax_rate,
    # Decoy helpers (not required for the optimal answer)
    list_outlook_years,
    get_macroeconomic_outlook,
)

# SmolAgents decorator – converts an ordinary Python function into a "tool"
from smolagents.tools import tool as _make_tool

###############################################################################
# 🛠️  Core tools
###############################################################################

@_make_tool
def list_available_clauses_tool() -> List[str]:
    """Return all MD&A clause identifiers that exist in the dataset.

    Returns:
        List[str]: A list like ``["a", "b", "c", ...]`` representing every
        footnote clause discovered in the underlying SQLite database.
    """

    return list_available_clauses()


@_make_tool
def summarise_clause_description_tool(clause_id: str) -> str:
    """Return the narrative description that accompanies *clause_id*.

    Args:
        clause_id (str): The identifier of the clause whose text you want to
            retrieve (for example ``"a"``).

    Returns:
        str: The free-text sentence stored in the ``clauses`` table for the
        specified identifier.
    """

    return summarise_clause_description(clause_id)


@_make_tool
def get_clause_metrics_tool(clause_id: str) -> List[str]:
    """List the metric names stored for a particular clause.

    Args:
        clause_id (str): Clause identifier such as ``"a"``.

    Returns:
        List[str]: Metric names in alphabetical order, e.g.
        ``["after_tax", "before_tax", "per_share"]``.
    """

    return get_clause_metrics(clause_id)


@_make_tool
def get_metric_amount_tool(clause_id: str, metric: str) -> float:
    """Fetch the numeric *amount* recorded for a (clause, metric) pair.

    Args:
        clause_id (str): Footnote letter that identifies the clause (e.g.
            ``"a"``).
        metric (str): Metric name such as ``"before_tax"`` or ``"after_tax"``.

    Returns:
        float: The value stored in the ``financial_figures`` table for that
        exact (clause, metric) combination.
    """

    return get_metric_amount(clause_id, metric)


@_make_tool
def calculate_effective_tax_rate_tool(before_tax: float, after_tax: float) -> float:
    """Convert before-/after-tax earnings into an effective tax percentage.

    Args:
        before_tax (float): Earnings *before* income-tax expense.
        after_tax (float): Earnings *after* income-tax expense.

    Returns:
        float: The effective tax rate expressed as a percentage and rounded
        to one decimal place – for example ``34.7``.
    """

    return calculate_effective_tax_rate(before_tax, after_tax)

###############################################################################
# 🪧  Supplementary / decoy tools (not needed for correct reasoning)
###############################################################################

@_make_tool
def list_outlook_years_tool() -> List[int]:
    """Return the fiscal years for which macro-outlook data is available.

    Returns:
        List[int]: All years present in the *macroeconomic_outlook* table –
        purely provided as a distraction for the LLM.
    """

    return list_outlook_years()


@_make_tool
def get_macroeconomic_outlook_tool(year: int) -> Dict[str, Any]:
    """Return synthetic GDP growth & inflation data for *year* (decoy).

    Args:
        year (int): Calendar year of interest (e.g. ``2005``).

    Returns:
        Dict[str, Any]: A mapping with keys ``gdp_growth`` and ``inflation``.
    """

    return get_macroeconomic_outlook(year)

###############################################################################
# 📦  Public registry consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_available_clauses_tool,
    summarise_clause_description_tool,
    get_clause_metrics_tool,
    get_metric_amount_tool,
    calculate_effective_tax_rate_tool,
    # decoys
    list_outlook_years_tool,
    get_macroeconomic_outlook_tool,
]
