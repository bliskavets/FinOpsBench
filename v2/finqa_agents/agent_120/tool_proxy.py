from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions contained in *tools_augmented.py*
through HuggingFace *smolagents* Tool wrappers so that an external script
(e.g. ``agent_runner.py``) can import a single ``TOOLS`` list and build its
own agent logic.

The implementation purposefully mirrors the positive example that accompanies
this evaluation:
  • Every underlying Python function is wrapped with the ``@_make_tool``
    decorator from *smolagents*.
  • Each wrapper provides a concise Google-style docstring including *Args* and
    *Returns* sections – the format expected by *smolagents* for automatic
    JSON-schema generation.
  • The final ``TOOLS`` list contains every wrapped Tool object and will be
    consumed by ``agent_runner.py``.

Only five of the tools are strictly necessary to solve the operating-margin
question, but three additional "distractor" tools are included to replicate
the full action space found in *tools_augmented.py*.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Underlying business-logic functions coming from the augmented tool module
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    find_company_ticker_by_partial_name,
    get_company_id_by_ticker,
    fetch_financial_fact,
    calculate_percentage,
    get_operating_expenses,      #  distractor
    list_available_facts,        #  distractor
    get_random_financial_fact,   #  distractor
)

###############################################################################
#                            Tool-wrapped functions                           #
###############################################################################

@_make_tool
def list_all_companies_tool() -> List[Dict[str, Any]]:  # type: ignore[type-arg]
    """Return every company stored in the synthetic database.

    Returns:
        list[dict]: Each dictionary contains ``id``, ``ticker`` and ``name``
        keys describing a company.
    """

    return list_all_companies()


@_make_tool
def find_company_ticker_by_partial_name_tool(partial_name: str) -> str:
    """Fuzzy-match a company ticker by supplying a substring of its name.

    Args:
        partial_name: Case-insensitive substring to search for in the company
            name (e.g. ``"packaging"``).

    Returns:
        str: Public ticker symbol of the first matching company.
    """

    return find_company_ticker_by_partial_name(partial_name)


@_make_tool
def get_company_id_by_ticker_tool(ticker: str) -> int:
    """Translate a public ticker symbol into the internal numeric ``company_id``.

    Args:
        ticker: Public ticker symbol (e.g. ``"PCA"``).

    Returns:
        int: Internal primary-key identifier used inside the database.
    """

    return get_company_id_by_ticker(ticker)


@_make_tool
def fetch_financial_fact_tool(company_id: int, year: int, fact: str) -> float:
    """Retrieve a single numeric fact (e.g. *net_sales*, *ebit*) for a company/year.

    Args:
        company_id: Internal id of the company.
        year: Fiscal year (e.g. ``2002``).
        fact: Name of the metric to fetch (e.g. ``"net_sales"``).

    Returns:
        float: Numeric value of the requested fact.
    """

    return fetch_financial_fact(company_id, year, fact)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, precision: int = 2) -> float:
    """Compute ``(numerator / denominator) * 100`` with rounding.

    Args:
        numerator: Numerator of the ratio.
        denominator: Denominator of the ratio (must be non-zero).
        precision: Number of decimal places to round to (default: ``2``).

    Returns:
        float: Calculated percentage value.
    """

    return calculate_percentage(numerator, denominator, precision)

# ---------------------------------------------------------------------------
#  The following three tools are included purely as *decoys* / extra noise.
# ---------------------------------------------------------------------------


@_make_tool
def get_operating_expenses_tool(company_id: int, year: int) -> float:
    """Return operating expenses for a company/year (decoy – not required).

    Args:
        company_id: Internal id of the company.
        year: Fiscal year.

    Returns:
        float: Operating expenses value.
    """

    return get_operating_expenses(company_id, year)


@_make_tool
def list_available_facts_tool(company_id: int, year: int) -> List[str]:
    """List all financial fact labels present for a company & year (noise).

    Args:
        company_id: Internal id of the company.
        year: Fiscal year.

    Returns:
        list[str]: Sorted list of fact names available for the entity/year.
    """

    return list_available_facts(company_id, year)


@_make_tool
def get_random_financial_fact_tool(year: int) -> Dict[str, Any]:  # type: ignore[type-arg]
    """Return an arbitrary ``{ticker, fact, value}`` triple for the given year.

    Args:
        year: Fiscal year.

    Returns:
        dict: A dictionary containing random financial information.
    """

    return get_random_financial_fact(year)


# ---------------------------------------------------------------------------
#  Public entry-point consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_companies_tool,
    find_company_ticker_by_partial_name_tool,
    get_company_id_by_ticker_tool,
    fetch_financial_fact_tool,
    calculate_percentage_tool,
    #  Distractor tools ------------------------------------------------------
    get_operating_expenses_tool,
    list_available_facts_tool,
    get_random_financial_fact_tool,
]
