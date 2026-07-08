from __future__ import annotations

"""tool_proxy.py

This module exposes a list named `TOOLS` containing *smolagents*-compatible
wrappers around the domain-specific helper functions implemented in
`tools_augmented.py`.  The wrappers are created via the
`smolagents.tools.tool` decorator so that the agent runner (agent_runner.py)
can import and use them directly.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Domain-specific implementations – imported from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_id_by_ticker,
    search_company_ids_by_name,
    list_reporting_periods,
    get_period_id,
    get_metric_value,
    calculate_shares_outstanding,
    get_basic_shares_outstanding,
    get_revenue,
    list_all_metric_codes,
    get_random_noise_fact,
)

################################################################################
#  Wrapper helpers – add canonical Args/Returns sections so that *smolagents*  #
#  can auto-generate the JSON schemas required for tool-calling LLMs.          #
################################################################################

@_make_tool
def find_company_id_by_ticker_tool(ticker: str) -> int:
    """Return the internal company-id for a given stock-ticker.

    Args:
        ticker: The company’s stock ticker symbol (e.g., "RSG").

    Returns:
        Integer primary-key used inside the synthetic database for the company.
    """

    return find_company_id_by_ticker(ticker)


@_make_tool
def search_company_ids_by_name_tool(substring: str) -> List[int]:
    """Fuzzy search for company-ids containing *substring* in their legal name.

    Args:
        substring: Portion of the company name to look for (case-insensitive).

    Returns:
        List of matching company-ids. May be empty if no matches exist.
    """

    return search_company_ids_by_name(substring)


@_make_tool
def list_reporting_periods_tool(company_id: int) -> List[str]:
    """List human-readable period names (e.g., "FY2008") for a company.

    Args:
        company_id: Internal id obtained from a company lookup.

    Returns:
        Unsorted list of period labels available for the company.
    """

    return list_reporting_periods(company_id)


@_make_tool
def get_period_id_tool(company_id: int, fiscal_year: int) -> int:
    """Resolve the database id for the full fiscal-year reporting period.

    Args:
        company_id: Internal company identifier.
        fiscal_year: Calendar year corresponding to the fiscal period (e.g., 2008).

    Returns:
        Primary-key (integer) of the *reporting_periods* row.
    """

    return get_period_id(company_id, fiscal_year)


@_make_tool
def get_metric_value_tool(period_id: int, metric_code: str) -> float:
    """Fetch a numeric fact for a given reporting period and metric code.

    Args:
        period_id: Foreign-key referencing *reporting_periods.id*.
        metric_code: Code such as "basic_earnings_per_share".

    Returns:
        Requested value as a float.
    """

    return get_metric_value(period_id, metric_code)


@_make_tool
def calculate_shares_outstanding_tool(income_millions: float, basic_eps: float) -> float:
    """Compute weighted-average *basic* shares outstanding (in millions).

    Args:
        income_millions: Income from continuing operations (MM USD).
        basic_eps: Basic earnings-per-share (USD/share).

    Returns:
        Shares outstanding expressed in millions, rounded to one decimal place.
    """

    return calculate_shares_outstanding(income_millions, basic_eps)


@_make_tool
def get_basic_shares_outstanding_tool(company_ticker: str, fiscal_year: int) -> float:
    """High-level convenience wrapper returning shares outstanding in one call.

    Args:
        company_ticker: Stock ticker symbol, e.g., "RSG".
        fiscal_year: Year of interest, e.g., 2008.

    Returns:
        Weighted-average basic shares outstanding (millions, 1-dp).
    """

    return get_basic_shares_outstanding(company_ticker, fiscal_year)


# ──────────────────────────── Distractor utilities ───────────────────────────

@_make_tool
def get_revenue_tool(company_ticker: str, fiscal_year: int) -> float:
    """Return *revenue* for the supplied company and year (irrelevant helper).

    Args:
        company_ticker: Company stock symbol.
        fiscal_year: Fiscal year.

    Returns:
        Revenue in millions of USD.
    """

    return get_revenue(company_ticker, fiscal_year)


@_make_tool
def list_all_metric_codes_tool() -> List[str]:
    """Return every metric code present in the database.

    Returns:
        List of all metric code strings.
    """

    return list_all_metric_codes()


@_make_tool
def get_random_noise_fact_tool() -> Tuple[str, float]:
    """Return a random (metric_code, value) pair from the database.

    Returns:
        Tuple where element-0 is the metric code (str) and element-1 is the value (float).
    """

    return get_random_noise_fact()


# ---------------------------------------------------------------------------
#  Public export – the list consumed by agent_runner.py                       
# ---------------------------------------------------------------------------

TOOLS = [
    find_company_id_by_ticker_tool,
    search_company_ids_by_name_tool,
    list_reporting_periods_tool,
    get_period_id_tool,
    get_metric_value_tool,
    calculate_shares_outstanding_tool,
    get_basic_shares_outstanding_tool,
    # distractors
    get_revenue_tool,
    list_all_metric_codes_tool,
    get_random_noise_fact_tool,
]
