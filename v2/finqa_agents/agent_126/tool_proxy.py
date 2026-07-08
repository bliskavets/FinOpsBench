from __future__ import annotations

"""tool_proxy.py
-------------------------------------------------------------------------------
Expose every callable contained in *tools_augmented.py* as a HuggingFace
*smolagents* tool.  We simply wrap the real implementation with the
`@smolagents.tools.tool` decorator so that a ``ToolCallingAgent`` can invoke
it.  The wrapper **names** intentionally match those referenced in
`agent_system_prompt.txt` (e.g. `lookup_company_id`) so that the LLM can call
exactly the functions it sees in the prompt.

Each wrapper’s docstring includes explicit *Args* / *Returns* sections because
`smolagents` parses these to build an OpenAI-function JSON schema.  Omitting a
parameter description would raise a `DocstringParsingException` – the problem
reported in the previous traceback.  The updated docstrings below satisfy that
requirement.
"""

from typing import Optional

from smolagents.tools import tool as _make_tool

import tools_augmented as _t  # real logic lives here – keep short alias

###############################################################################
# Core tools required for the dividend-shares reasoning chain
###############################################################################


@_make_tool
def lookup_company_id(company_name: str) -> Optional[int]:
    """Return the database *id* (surrogate key) for a given company name.

    Args:
        company_name: Human-readable company name (e.g. "ACME").

    Returns:
        The integer primary-key of the company, or ``None`` if the company is
        not present in the synthetic database.
    """

    return _t.lookup_company_id(company_name)


@_make_tool
def fetch_dividend_total_billion(company_id: int, fiscal_year: int) -> float:
    """Retrieve **aggregate** cash dividends for a company & year.

    Args:
        company_id: Internal identifier obtained via ``lookup_company_id``.
        fiscal_year: Calendar / fiscal year of interest (e.g. ``2016``).

    Returns:
        Total dividends declared, expressed in **billions of USD**.
    """

    return _t.fetch_dividend_total_billion(company_id, fiscal_year)


@_make_tool
def fetch_dividend_per_share_usd(company_id: int, fiscal_year: int) -> float:
    """Retrieve the *per-common-share* cash dividend for a company & year.

    Args:
        company_id: Internal identifier obtained via ``lookup_company_id``.
        fiscal_year: Calendar / fiscal year of interest (e.g. ``2016``).

    Returns:
        Dividend per common share expressed in **USD** (e.g. ``6.77`` means
        $6.77 per share).
    """

    return _t.fetch_dividend_per_share_usd(company_id, fiscal_year)


@_make_tool
def convert_billions_to_dollars(amount_billion: float) -> float:
    """Convert a monetary figure from *billions* of USD to plain dollars.

    Args:
        amount_billion: Monetary amount expressed in billions of dollars (e.g.
            ``2.0`` → $2 000 000 000).

    Returns:
        The same amount expressed in dollars.
    """

    return _t.convert_billions_to_dollars(amount_billion)


@_make_tool
def convert_to_millions(value: float) -> float:
    """Convert an absolute quantity to its representation in *millions*.

    Args:
        value: Absolute quantity (e.g. number of shares) expressed as a raw
            number.

    Returns:
        The value divided by **1 000 000** – i.e. the same quantity expressed
        in millions.
    """

    return _t.convert_to_millions(value)

###############################################################################
# Supplemental / distractor tools (not required for the optimal solution)
###############################################################################


@_make_tool
def get_share_repurchases_million_shares(company_name: str, fiscal_year: int) -> float:
    """Return shares *repurchased* (in millions) for a company & year.

    Args:
        company_name: Human-readable company name (e.g. "ACME").
        fiscal_year: Calendar / fiscal year of interest.

    Returns:
        Number of shares repurchased during the given year, expressed in
        millions.  If the database contains no record the function returns
        ``0.0``.
    """

    return _t.get_share_repurchases_million_shares(company_name, fiscal_year)


@_make_tool
def get_stock_split_ratio(company_name: str, effective_date: str) -> Optional[str]:
    """Look up the stock-split ratio for a company on a specific date.

    Args:
        company_name: Human-readable company name.
        effective_date: ISO-formatted date string (``YYYY-MM-DD``) on which a
            potential split could have occurred.

    Returns:
        A string such as ``"2:1"`` if a split occurred on that date; otherwise
        ``None``.
    """

    return _t.get_stock_split_ratio(company_name, effective_date)

###############################################################################
# Public list imported by agent_runner.py
###############################################################################

TOOLS = [
    lookup_company_id,
    fetch_dividend_total_billion,
    fetch_dividend_per_share_usd,
    convert_billions_to_dollars,
    convert_to_millions,
    # Distractors
    get_share_repurchases_million_shares,
    get_stock_split_ratio,
]
