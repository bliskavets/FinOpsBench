from __future__ import annotations

"""tool_proxy.py – exposes the finance-domain helpers as *smolagents* tools.

The *agent_runner.py* script expects a ``TOOLS`` variable containing a list
of *smolagents* ``Tool`` objects.  We therefore wrap the public functions
implemented in ``tools_augmented.py`` with the ``@tool`` decorator supplied by
HuggingFace’s **smolagents** package and export them in the required list.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    lookup_company_id,
    lookup_date_id,
    get_cumulative_value_by_ids,
    get_cumulative_value,
    compute_growth_factor,
    compute_profit,
    round_to_nearest_thousand,
    list_companies_with_outsized_growth,
    get_random_finance_quote,
)

###############################################################################
#                          Thin, LLM-visible wrappers                         #
###############################################################################


@_make_tool
def lookup_company_id_tool(company_name: str) -> Optional[int]:
    """Return the internal database identifier for *company_name*.

    Args:
        company_name: Exact text of the company / index name (case-sensitive).
    Returns:
        Integer primary-key id or *None* if the name is not found.
    """

    return lookup_company_id(company_name)


@_make_tool
def lookup_date_id_tool(date_text: str) -> Optional[int]:
    """Translate a date string such as ``"1/3/2009"`` into its row id.

    Args:
        date_text: Original date format used in the filings.
    Returns:
        Integer id from the *dates* table or *None* if not present.
    """

    return lookup_date_id(date_text)


@_make_tool
def get_cumulative_value_by_ids_tool(company_id: int, date_id: int) -> Optional[float]:
    """Fetch the cumulative-return metric via raw surrogate keys.

    Args:
        company_id: Id from *companies* table.
        date_id: Id from *dates* table.
    Returns:
        Float cumulative value or *None* if the pair is missing.
    """

    return get_cumulative_value_by_ids(company_id, date_id)


@_make_tool
def get_cumulative_value_tool(company_name: str, date_text: str) -> Optional[float]:
    """Convenience wrapper that resolves name and date then fetches the value.

    Args:
        company_name: Exact name of the company or index.
        date_text: Date string, e.g. ``"1/2/2010"``.
    Returns:
        Float cumulative value or *None*.
    """

    return get_cumulative_value(company_name, date_text)


@_make_tool
def compute_growth_factor_tool(start_cum: float, end_cum: float) -> float:
    """Compute the multiplicative growth factor between two cumulative values.

    Args:
        start_cum: Cumulative value on the investment date.
        end_cum: Cumulative value on the liquidation date.
    Returns:
        ``end_cum / start_cum``.
    """

    return compute_growth_factor(start_cum, end_cum)


@_make_tool
def compute_profit_tool(initial_investment: float, growth_factor: float) -> float:
    """Convert an initial investment and growth factor into profit dollars.

    Args:
        initial_investment: Dollar amount originally invested.
        growth_factor: Multiplicative growth factor.
    Returns:
        Profit only (final balance minus initial investment).
    """

    return compute_profit(initial_investment, growth_factor)


@_make_tool
def round_to_nearest_thousand_tool(value: float) -> int:
    """Round *value* to the nearest thousand dollars.

    Args:
        value: Monetary figure.
    Returns:
        Rounded integer.
    """

    return round_to_nearest_thousand(value)


###############################################################################
#        Supplemental / noisy tools – not required for the core answer       #
###############################################################################


@_make_tool
def list_companies_with_outsized_growth_tool(year: int, threshold_factor: float = 2.0) -> List[str]:
    """Return names of companies whose cumulative return exceeded a threshold.

    Args:
        year: Fiscal year to inspect (e.g., ``2011``).
        threshold_factor: Multiplicative hurdle; a value of ``2.0`` means the
            cumulative return must have exceeded *200 %* (i.e. the investment
            more than doubled) at some point during *year*.
    Returns:
        A list of company or index names that satisfied the condition.
    """

    return list_companies_with_outsized_growth(year, threshold_factor)


@_make_tool
def get_random_finance_quote_tool() -> str:
    """Return an inspirational (yet largely irrelevant) finance quote.

    Args:
    Returns:
        A short, motivational quotation about investing or finance.
    """

    return get_random_finance_quote()


###############################################################################
#                                Tool list                                   #
###############################################################################

TOOLS = [
    lookup_company_id_tool,
    lookup_date_id_tool,
    get_cumulative_value_by_ids_tool,
    get_cumulative_value_tool,
    compute_growth_factor_tool,
    compute_profit_tool,
    round_to_nearest_thousand_tool,
    list_companies_with_outsized_growth_tool,
    get_random_finance_quote_tool,
]
