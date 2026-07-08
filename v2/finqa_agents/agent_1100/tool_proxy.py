from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helpers contained in ``tools_augmented`` as
HuggingFace *smolagents* tools.  Each helper is wrapped with the
``@smolagents.tools.tool`` decorator (aliased here to ``_make_tool``) and then
collected into the ``TOOLS`` list consumed by *agent_runner.py*.
"""

from typing import List, Dict, Any

from tools_augmented import (
    list_companies,
    get_company_id_by_ticker,
    get_share_classes,
    list_quarters_for_year,
    get_quarterly_high_price,
    calculate_growth_rate,
    # – decoys –
    get_quarterly_low_price,
    get_latest_close_price,
)

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Core, task-relevant tools
# ---------------------------------------------------------------------------

@_make_tool
def list_companies_tool() -> List[Dict[str, Any]]:
    """Return an exhaustive list of companies present in the database.

    Returns:
        List[Dict[str, Any]]: Each element contains the keys ``company_id``,
        ``ticker`` and ``name``.
    """

    return list_companies()


@_make_tool
def get_company_id_by_ticker_tool(ticker: str) -> int:
    """Translate a stock-market *ticker* into its numeric ``company_id``.

    Args:
        ticker: Stock-market ticker symbol (case-insensitive, e.g. "XYZ").

    Returns:
        int: The ``company_id`` corresponding to *ticker*.
    """

    return get_company_id_by_ticker(ticker)


@_make_tool
def get_share_classes_tool(company_id: int) -> List[Dict[str, Any]]:
    """List every share class belonging to the supplied company.

    Args:
        company_id: Identifier obtained via :pyfunc:`list_companies_tool` or
            :pyfunc:`get_company_id_by_ticker_tool`.

    Returns:
        List[Dict[str, Any]]: Each dict has ``class_id`` and ``class_name``.
    """

    return get_share_classes(company_id)


@_make_tool
def list_quarters_for_year_tool(company_id: int, class_id: int, year: int) -> List[str]:
    """Enumerate quarter labels for a (company, share-class, year) tuple.

    Args:
        company_id: Company identifier.
        class_id: Share-class identifier.
        year: Calendar year (e.g. 2005).

    Returns:
        List[str]: Quarter labels such as "quarter ended september 30".
    """

    return list_quarters_for_year(company_id, class_id, year)


@_make_tool
def get_quarterly_high_price_tool(
    company_id: int,
    class_id: int,
    year: int,
    quarter_label: str,
) -> float:
    """Retrieve the *high* trading price for the specified quarterly row.

    Args:
        company_id: Company identifier.
        class_id: Share-class identifier.
        year: Calendar year.
        quarter_label: Exact label produced by
            :pyfunc:`list_quarters_for_year_tool`.

    Returns:
        float: Highest recorded price for that quarter.
    """

    return get_quarterly_high_price(company_id, class_id, year, quarter_label)


@_make_tool
def calculate_growth_rate_tool(initial_price: float, final_price: float) -> float:
    """Calculate the percentage growth from *initial_price* to *final_price*.

    Args:
        initial_price: Starting value.
        final_price: Ending value.

    Returns:
        float: Percentage growth (not formatted with a % sign).
    """

    return calculate_growth_rate(initial_price, final_price)

# ---------------------------------------------------------------------------
# Decoy / supplementary tools – included so the toolbox mirrors full env
# ---------------------------------------------------------------------------

@_make_tool
def get_quarterly_low_price_tool(
    company_id: int,
    class_id: int,
    year: int,
    quarter_label: str,
) -> float:
    """Return the *low* price for the specified quarter (mostly a distraction).

    Args:
        company_id: Company identifier.
        class_id: Share-class identifier.
        year: Calendar year.
        quarter_label: Quarter label string.

    Returns:
        float: Lowest recorded price for that quarter.
    """

    return get_quarterly_low_price(company_id, class_id, year, quarter_label)


@_make_tool
def get_latest_close_price_tool(company_id: int, class_id: int) -> float:
    """Return the most recent *close* price for the given share class.

    Args:
        company_id: Company identifier.
        class_id: Share-class identifier.

    Returns:
        float: Latest closing price for the share class.
    """

    return get_latest_close_price(company_id, class_id)

# ---------------------------------------------------------------------------
# Public export consumed by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    list_companies_tool,
    get_company_id_by_ticker_tool,
    get_share_classes_tool,
    list_quarters_for_year_tool,
    get_quarterly_high_price_tool,
    calculate_growth_rate_tool,
    # – decoys –
    get_quarterly_low_price_tool,
    get_latest_close_price_tool,
]
